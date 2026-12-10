"""Mock seslendirme (SRS 6.3, 2.7; T4.3).

Sessiz mono WAV üretir; süre = kelime sayısı × 0,4 sn (deterministik, sesten bağımsız).
Kelime: boşlukla ayrılmış parça. Boş/yalnızca boşluk metin 1 kelime sayılır
(sahne anlatımı en az 1 karakterdir, FR-06b; sıfır süreli sahne oluşmaz).
Hata enjeksiyonu: zaman aşımı/5xx fırlatılır; INVALID_OUTPUT geçersiz (WAV olmayan)
dosya yazar ve 0 sn döner; BANNED_WORD sese uygulanmaz.
"""

import wave
from pathlib import Path

from app.adapters.base import AdapterKind, Speech
from app.adapters.faults import FaultInjector
from app.config import TextFault
from app.enums import Voice

SECONDS_PER_WORD = 0.4
SAMPLE_RATE = 22_050
SAMPLE_WIDTH = 2  # 16 bit


def word_count(text: str) -> int:
    return max(1, len(text.split()))


def speech_duration(text: str) -> float:
    """Kelime sayısı × 0,4 sn, 0,1 sn hassasiyetle (ondalık hatası olmadan)."""
    return round(word_count(text) * 4 / 10, 1)


class MockSpeechSynthesizer:
    def __init__(self, faults: FaultInjector) -> None:
        self._faults = faults

    def synthesize(self, *, text: str, voice: Voice, output_path: Path) -> Speech:
        fault = self._faults.text_fault(AdapterKind.SPEECH)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        if fault is TextFault.INVALID_OUTPUT:
            output_path.write_bytes(b"not a wav file")
            return Speech(path=output_path, duration_s=0.0)

        duration = speech_duration(text)
        frames = word_count(text) * SAMPLE_RATE * 4 // 10  # tam sayı: 0,4 sn = 8820 kare
        with wave.open(str(output_path), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(SAMPLE_WIDTH)
            wav.setframerate(SAMPLE_RATE)
            wav.writeframes(b"\x00" * SAMPLE_WIDTH * frames)
        return Speech(path=output_path, duration_s=duration)
