"""Mock/sandbox adaptörlerine hata enjeksiyonu (C-01, NFR-05d, ARCHITECTURE §5).

Manuel testte `FAULT_*` ayarlarıyla, otomatik testte `faults` fikstürüyle açılır.
Zaman aşımı ve 5xx doğrudan istisna olarak fırlatılır; "geçersiz çıktı" ve
"yasaklı kelime" mock'un üreteceği çıktıyı bozar (mock `text_fault` sonucuna bakar).
"""

from collections import deque
from collections.abc import Callable, Iterable

from app.adapters.base import (
    AdapterKind,
    AdapterTimeout,
    AdapterUnavailable,
    PublishError,
)
from app.config import PublishFault, Settings, TextFault

_TEXT_KINDS = (
    AdapterKind.SCRIPT,
    AdapterKind.CAPTION,
    AdapterKind.TOPIC,
    AdapterKind.SPEECH,
    AdapterKind.VISUAL,
    AdapterKind.VIDEO_SEARCH,  # INVALID_OUTPUT: boş sonuç
    AdapterKind.VIDEO_ANALYZER,
    AdapterKind.TREND_WRITER,
)

# Sandbox yükleme hatası → (PublishAttempt.error_code, geçici mi) — BR-09
_PUBLISH_ERRORS = {
    PublishFault.TIMEOUT: ("PLATFORM_TIMEOUT", True),
    PublishFault.SERVER_ERROR: ("PLATFORM_5XX", True),
    PublishFault.RATE_LIMIT: ("PLATFORM_429", True),
    PublishFault.PERMANENT: ("PLATFORM_4XX", False),
}


def _no_sleep(_seconds: float) -> None:
    return None


class FaultInjector:
    def __init__(
        self,
        *,
        latency_ms: int = 0,
        sleep: Callable[[float], None] = _no_sleep,
    ) -> None:
        self._text: dict[AdapterKind, TextFault] = dict.fromkeys(_TEXT_KINDS, TextFault.NONE)
        self._publish_default = PublishFault.NONE
        self._publish_queue: deque[PublishFault] = deque()
        self.latency_ms = latency_ms
        self._sleep = sleep

    @classmethod
    def from_settings(cls, settings: Settings, sleep: Callable[[float], None]) -> "FaultInjector":
        faults = cls(latency_ms=settings.fault_latency_ms, sleep=sleep)
        for kind in (AdapterKind.SCRIPT, AdapterKind.CAPTION, AdapterKind.TOPIC):
            faults.set_text(kind, settings.fault_llm)
        faults.set_text(AdapterKind.SPEECH, settings.fault_tts)
        faults.set_text(AdapterKind.VISUAL, settings.fault_visual)
        faults.set_text(AdapterKind.VIDEO_SEARCH, settings.fault_trend)
        faults.set_text(AdapterKind.VIDEO_ANALYZER, settings.fault_trend)
        faults.set_text(AdapterKind.TREND_WRITER, settings.fault_trend)
        faults.set_publish(settings.fault_publish)
        return faults

    # --- metin / ses / görsel ---

    def set_text(self, kind: AdapterKind, fault: TextFault) -> None:
        if kind not in self._text:
            raise ValueError(f"{kind} metin/ses/görsel adaptörü değil")
        self._text[kind] = fault

    def text_fault(self, kind: AdapterKind) -> TextFault:
        """Mock çağrısının başında çağrılır: gecikme uygular, zaman aşımı/5xx'i fırlatır,
        çıktıyı bozması gereken hatayı (INVALID_OUTPUT, BANNED_WORD) veya NONE döner."""
        self._delay()
        fault = self._text[kind]
        if fault is TextFault.TIMEOUT:
            raise AdapterTimeout(kind.value)
        if fault is TextFault.SERVER_ERROR:
            raise AdapterUnavailable(kind.value)
        return fault

    # --- platform yükleme ---

    def set_publish(self, fault: PublishFault) -> None:
        """Kuyruk boşken her yüklemeye uygulanacak varsayılan sonuç."""
        self._publish_default = fault

    def queue_publish(self, faults: Iterable[PublishFault]) -> None:
        """Sıradaki N yüklemenin sonucu (ör. [SERVER_ERROR, NONE] → önce 5xx, sonra başarı)."""
        self._publish_queue.extend(faults)

    def clear_publish_queue(self) -> None:
        self._publish_queue.clear()

    def check_publish(self) -> None:
        """Sandbox `upload` başında çağrılır; hata varsa `PublishError` fırlatır."""
        self._delay()
        fault = self._publish_queue.popleft() if self._publish_queue else self._publish_default
        if fault is not PublishFault.NONE:
            code, transient = _PUBLISH_ERRORS[fault]
            raise PublishError(code, transient=transient)

    def reset(self) -> None:
        for kind in self._text:
            self._text[kind] = TextFault.NONE
        self._publish_default = PublishFault.NONE
        self._publish_queue.clear()
        self.latency_ms = 0

    def _delay(self) -> None:
        if self.latency_ms:
            self._sleep(self.latency_ms / 1000)
