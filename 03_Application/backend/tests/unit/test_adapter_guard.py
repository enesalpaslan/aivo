"""T4.7 — Adaptör zaman aşımı ve hata eşleme (NFR-05d, FR-06d, BR-09)."""

import threading
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Annotated

import pytest
from fastapi import APIRouter, Depends
from fastapi.testclient import TestClient

from app.adapters.base import (
    LLM_TIMEOUT_S,
    PLATFORM_TIMEOUT_S,
    AdapterInvalidOutput,
    AdapterKind,
    AdapterTimeout,
    AdapterUnavailable,
    BrandContext,
    PublishError,
)
from app.adapters.factory import AdapterFactory, get_adapters
from app.adapters.guard import call_ai, call_platform, run_with_timeout
from app.config import PublishFault, TextFault
from app.enums import Language, Sector, Tone
from app.errors import AppError
from app.main import create_app
from tests.conftest import make_settings


def _raise(exc: BaseException) -> None:
    raise exc


@pytest.mark.req("FR-06", "BR-09")
def test_timeout_constants() -> None:
    assert (LLM_TIMEOUT_S, PLATFORM_TIMEOUT_S) == (30, 60)


@pytest.mark.req("NFR-05")
def test_run_with_timeout_returns_value() -> None:
    assert run_with_timeout(lambda x: x * 2, 1, x=21) == 42


@pytest.mark.req("NFR-05")
def test_run_with_timeout_does_not_wait_for_slow_call() -> None:
    release = threading.Event()
    started = time.monotonic()
    with pytest.raises(AdapterTimeout):
        run_with_timeout(release.wait, 0.05, timeout=5)
    assert time.monotonic() - started < 1
    release.set()


# --- AI ---


@pytest.mark.req("NFR-05", "FR-06")
@pytest.mark.parametrize(
    ("exc", "code"),
    [
        (AdapterTimeout("x"), "AI_SERVICE_UNAVAILABLE"),
        (AdapterUnavailable("x"), "AI_SERVICE_UNAVAILABLE"),
        (RuntimeError("bağlantı koptu"), "AI_SERVICE_UNAVAILABLE"),
        (AdapterInvalidOutput("x"), "AI_INVALID_OUTPUT"),
    ],
)
def test_ai_error_mapping(exc: Exception, code: str) -> None:
    with pytest.raises(AppError) as err:
        call_ai(_raise, exc=exc)
    assert err.value.code == code


@pytest.mark.req("NFR-05")
def test_ai_app_error_passes_through() -> None:
    with pytest.raises(AppError) as err:
        call_ai(_raise, exc=AppError("BRAND_WORD_VIOLATION"))
    assert err.value.code == "BRAND_WORD_VIOLATION"


@pytest.mark.req("FR-06", "NFR-05")
def test_ai_slow_call_times_out() -> None:
    release = threading.Event()
    with pytest.raises(AppError) as err:
        call_ai(release.wait, timeout_s=0.05, timeout=5)
    release.set()
    assert err.value.code == "AI_SERVICE_UNAVAILABLE"


@pytest.mark.req("FR-06")
def test_ai_success_returns_result() -> None:
    assert call_ai(lambda topic: topic.upper(), topic="kahve") == "KAHVE"


# --- platform ---


@pytest.mark.req("BR-09", "NFR-05")
@pytest.mark.parametrize(
    ("exc", "code", "transient"),
    [
        (AdapterTimeout("x"), "PLATFORM_TIMEOUT", True),
        (AdapterUnavailable("x"), "PLATFORM_5XX", True),
        (RuntimeError("x"), "PLATFORM_5XX", True),
        (PublishError("PLATFORM_4XX", transient=False), "PLATFORM_4XX", False),
        (PublishError("PLATFORM_429", transient=True), "PLATFORM_429", True),
    ],
)
def test_platform_error_mapping(exc: Exception, code: str, transient: bool) -> None:
    with pytest.raises(PublishError) as err:
        call_platform(_raise, exc=exc)
    assert (err.value.error_code, err.value.transient) == (code, transient)


@pytest.mark.req("BR-09")
def test_platform_slow_call_is_transient_timeout() -> None:
    release = threading.Event()
    with pytest.raises(PublishError) as err:
        call_platform(release.wait, timeout_s=0.05, timeout=5)
    release.set()
    assert (err.value.error_code, err.value.transient) == ("PLATFORM_TIMEOUT", True)


@pytest.mark.req("BR-09")
def test_platform_success() -> None:
    assert call_platform(lambda: "ok") == "ok"


# --- uçtan uca: hata enjeksiyonu → tanımlı kod, uygulama yanıt vermeye devam eder ---

BRAND = BrandContext("Moda Kahve", Sector.FOOD_BEVERAGE, "Kahve severler", Tone.FRIENDLY)
probe = APIRouter(prefix="/_probe")


@probe.post("/script")
def probe_script(adapters: Annotated[AdapterFactory, Depends(get_adapters)]) -> dict[str, str]:
    gen = adapters.script_generator()
    script = call_ai(
        gen.generate_script,
        timeout_s=0.2,
        topic="Kış kahveleri",
        language=Language.TR,
        target_duration_s=30,
        brand=BRAND,
    )
    return {"title": script.title}


@pytest.fixture
def probe_client(tmp_path: Path) -> Iterator[TestClient]:
    app = create_app(make_settings(tmp_path))
    app.include_router(probe, prefix="/api")
    with TestClient(app) as c:
        yield c


@pytest.mark.req("NFR-05", "C-01")
@pytest.mark.parametrize(
    ("fault", "latency_ms", "status", "code"),
    [
        (TextFault.TIMEOUT, 0, 503, "AI_SERVICE_UNAVAILABLE"),
        (TextFault.SERVER_ERROR, 0, 503, "AI_SERVICE_UNAVAILABLE"),
        (TextFault.NONE, 1_000, 503, "AI_SERVICE_UNAVAILABLE"),  # gerçek gecikme > süre
    ],
)
def test_injected_faults_return_codes_and_app_keeps_serving(
    probe_client: TestClient, fault: TextFault, latency_ms: int, status: int, code: str
) -> None:
    factory: AdapterFactory = probe_client.app.state.adapters  # type: ignore[attr-defined]
    factory.faults.set_text(AdapterKind.SCRIPT, fault)
    factory.faults.latency_ms = latency_ms
    factory.faults._sleep = time.sleep
    started = time.monotonic()
    resp = probe_client.post("/api/_probe/script")
    assert time.monotonic() - started < 0.9
    assert resp.status_code == status
    assert resp.json()["error"]["code"] == code
    assert "Traceback" not in resp.text
    assert probe_client.get("/api/health").json() == {"status": "ok"}  # NFR-05d
    factory.faults.reset()
    assert probe_client.post("/api/_probe/script").json() == {"title": "Kış kahveleri"}


@pytest.mark.req("NFR-05", "C-01")
def test_invalid_output_from_real_mock_is_validated_by_service(probe_client: TestClient) -> None:
    """Mock geçersiz çıktıyı döndürür (K-21); ayrıştırılmış çıktının doğrulaması servistedir."""
    factory: AdapterFactory = probe_client.app.state.adapters  # type: ignore[attr-defined]
    factory.faults.set_text(AdapterKind.SCRIPT, TextFault.INVALID_OUTPUT)
    assert probe_client.post("/api/_probe/script").json() == {"title": ""}


@pytest.mark.req("BR-09", "C-01")
def test_publish_faults_through_guard(tmp_path: Path) -> None:
    factory = AdapterFactory.from_settings(make_settings(tmp_path))
    factory.faults.queue_publish([PublishFault.SERVER_ERROR])
    publisher = factory.platform_publisher()
    with pytest.raises(PublishError) as err:
        call_platform(
            publisher.upload,
            platform="TIKTOK",
            access_token="x",
            video_path=tmp_path / "v.mp4",
            caption="a",
        )
    assert (err.value.error_code, err.value.transient) == ("PLATFORM_5XX", True)
