"""Adaptör çağrılarında zaman aşımı ve hata eşleme (NFR-05d, FR-06d, BR-09; T4.7).

Servisler adaptörü doğrudan değil bu sarmalayıcılarla çağırır:
- `call_ai(fn, ...)`: 30 sn (LLM). Zaman aşımı, 5xx ve beklenmeyen istisna →
  `AppError("AI_SERVICE_UNAVAILABLE")`; ayrıştırılamayan yanıt (`AdapterInvalidOutput`) →
  `AppError("AI_INVALID_OUTPUT")`. Kurala uymayan ama ayrıştırılmış çıktı (FR-06b,
  BR-07, BR-13) servis katmanında ayrıca doğrulanır.
- `call_platform(fn, ...)`: 60 sn. Sonuç ya başarı ya `PublishError`'dır (BR-09 sınıfı:
  zaman aşımı / 5xx / 429 geçici, diğer 4xx kalıcı); beklenmeyen istisna geçici sayılır.

Zaman aşımı ayrı bir iş parçacığında beklenerek uygulanır: çağrı süreyi aşarsa
istek bekletilmez, hata hemen döner; geride kalan çağrı tamamlanınca sonucu atılır.
Uygulama bu sırada başka isteklere yanıt vermeye devam eder.
"""

import logging
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeout

from app.adapters.base import (
    LLM_TIMEOUT_S,
    PLATFORM_TIMEOUT_S,
    AdapterInvalidOutput,
    AdapterTimeout,
    AdapterUnavailable,
    PublishError,
)
from app.errors import AppError

log = logging.getLogger("aivo.adapters")

# Zaman aşımına uğrayan çağrılar arka planda bitene kadar bir iş parçacığı tutar;
# 8 işçi, tek makinedeki eşzamanlı AI/platform çağrıları için yeterli (NFR ortamı).
_executor = ThreadPoolExecutor(max_workers=8, thread_name_prefix="adapter")


def run_with_timeout[T](fn: Callable[..., T], timeout_s: float, /, **kwargs: object) -> T:
    """`fn(**kwargs)`'ı en fazla `timeout_s` saniye bekler; aşılırsa `AdapterTimeout`."""
    return _wait(_executor.submit(fn, **kwargs), timeout_s, None, timeout_s)


def run_with_progress[T](
    fn: Callable[..., T],
    timeout_s: float,
    on_tick: Callable[[], None],
    tick_s: float,
    /,
    **kwargs: object,
) -> T:
    """`run_with_timeout` gibi; beklerken her `tick_s` saniyede `on_tick` **çağıran iş
    parçacığında** çalışır (ör. render ilerlemesini veritabanına yazmak; FR-20(e))."""
    return _wait(_executor.submit(fn, **kwargs), timeout_s, on_tick, tick_s)


def _wait[T](
    future: Future[T], timeout_s: float, on_tick: Callable[[], None] | None, tick_s: float
) -> T:
    deadline = time.monotonic() + timeout_s
    while True:
        remaining = deadline - time.monotonic()
        wait = min(tick_s, remaining)
        try:
            return future.result(timeout=max(wait, 0))
        except FutureTimeout:
            if remaining <= wait:
                future.cancel()
                raise AdapterTimeout(f"{timeout_s} sn içinde yanıt yok") from None
            if on_tick is not None:
                on_tick()


def call_ai[T](fn: Callable[..., T], /, *, timeout_s: float = LLM_TIMEOUT_S, **kwargs: object) -> T:
    name = getattr(fn, "__qualname__", "ai")
    try:
        return run_with_timeout(fn, timeout_s, **kwargs)
    except AdapterInvalidOutput:
        log.warning("AI geçersiz çıktı", extra={"adapter": name})
        raise AppError("AI_INVALID_OUTPUT") from None
    except (AdapterTimeout, AdapterUnavailable) as exc:
        log.warning(
            "AI servisi yanıt vermedi", extra={"adapter": name, "reason": type(exc).__name__}
        )
        raise AppError("AI_SERVICE_UNAVAILABLE") from None
    except AppError:
        raise
    except Exception:
        log.exception("AI adaptöründe beklenmeyen hata", extra={"adapter": name})
        raise AppError("AI_SERVICE_UNAVAILABLE") from None


def call_platform[T](
    fn: Callable[..., T], /, *, timeout_s: float = PLATFORM_TIMEOUT_S, **kwargs: object
) -> T:
    try:
        return run_with_timeout(fn, timeout_s, **kwargs)
    except PublishError:
        raise
    except AdapterTimeout:
        raise PublishError("PLATFORM_TIMEOUT", transient=True) from None
    except AdapterUnavailable:
        raise PublishError("PLATFORM_5XX", transient=True) from None
    except Exception:
        log.exception("Platform adaptöründe beklenmeyen hata")
        raise PublishError("PLATFORM_5XX", transient=True) from None
