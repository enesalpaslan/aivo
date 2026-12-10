"""T4.3 — Mock seslendirme: kelime başına 0,4 sn sessiz WAV (SRS 2.7)."""

import wave
from pathlib import Path

import pytest

from app.adapters.base import AdapterKind, AdapterTimeout, AdapterUnavailable
from app.adapters.factory import AdapterFactory
from app.adapters.faults import FaultInjector
from app.adapters.mock.speech import MockSpeechSynthesizer, speech_duration, word_count
from app.config import Settings, TextFault
from app.enums import Voice


def _wav(path: Path) -> tuple[int, int, int, float, bytes]:
    with wave.open(str(path), "rb") as wav:
        frames = wav.readframes(wav.getnframes())
        return (
            wav.getnchannels(),
            wav.getsampwidth(),
            wav.getframerate(),
            wav.getnframes() / wav.getframerate(),
            frames,
        )


@pytest.mark.req("C-01")
@pytest.mark.parametrize(
    ("text", "words", "seconds"),
    [
        ("bir iki üç dört beş altı yedi sekiz dokuz on", 10, 4.0),  # GELISTIRME T4.3 örneği
        ("Merhaba", 1, 0.4),
        ("  taze   kahve\nhazır \t", 3, 1.2),
        ("...", 1, 0.4),
        ("   ", 1, 0.4),
        (" ".join(["kelime"] * 60), 60, 24.0),
    ],
)
def test_duration_is_words_times_04(
    faults: FaultInjector, tmp_path: Path, text: str, words: int, seconds: float
) -> None:
    assert word_count(text) == words
    assert speech_duration(text) == seconds
    out = tmp_path / "sahne.wav"
    speech = MockSpeechSynthesizer(faults).synthesize(
        text=text, voice=Voice.TR_FEMALE, output_path=out
    )
    assert speech.path == out
    assert speech.duration_s == seconds
    channels, width, rate, real, frames = _wav(out)
    assert (channels, width, rate) == (1, 2, 22_050)
    assert real == pytest.approx(seconds, abs=1e-6)
    assert set(frames) == {0}  # sessiz


@pytest.mark.req("C-01")
def test_deterministic_and_voice_independent(faults: FaultInjector, tmp_path: Path) -> None:
    tts = MockSpeechSynthesizer(faults)
    paths = []
    for voice in Voice:
        out = tmp_path / f"{voice}.wav"
        tts.synthesize(text="Yeni menümüz hazır", voice=voice, output_path=out)
        paths.append(out.read_bytes())
    assert len(set(paths)) == 1


@pytest.mark.req("C-01")
def test_creates_missing_directories(faults: FaultInjector, tmp_path: Path) -> None:
    out = tmp_path / "projeler" / "7" / "ses" / "1.wav"
    MockSpeechSynthesizer(faults).synthesize(text="kahve", voice=Voice.EN_MALE, output_path=out)
    assert out.exists()


@pytest.mark.req("C-01", "NFR-05")
@pytest.mark.parametrize(
    ("fault", "error"),
    [(TextFault.TIMEOUT, AdapterTimeout), (TextFault.SERVER_ERROR, AdapterUnavailable)],
)
def test_injected_errors(
    faults: FaultInjector, tmp_path: Path, fault: TextFault, error: type[Exception]
) -> None:
    faults.set_text(AdapterKind.SPEECH, fault)
    out = tmp_path / "a.wav"
    with pytest.raises(error):
        MockSpeechSynthesizer(faults).synthesize(text="x", voice=Voice.TR_MALE, output_path=out)
    assert not out.exists()


@pytest.mark.req("C-01", "NFR-05")
def test_invalid_output_writes_broken_file(faults: FaultInjector, tmp_path: Path) -> None:
    faults.set_text(AdapterKind.SPEECH, TextFault.INVALID_OUTPUT)
    out = tmp_path / "a.wav"
    speech = MockSpeechSynthesizer(faults).synthesize(
        text="bir iki", voice=Voice.TR_MALE, output_path=out
    )
    assert speech.duration_s == 0.0
    with pytest.raises(wave.Error), wave.open(str(out), "rb"):
        pass


@pytest.mark.req("C-01")
def test_banned_word_fault_does_not_affect_speech(faults: FaultInjector, tmp_path: Path) -> None:
    faults.set_text(AdapterKind.SPEECH, TextFault.BANNED_WORD)
    speech = MockSpeechSynthesizer(faults).synthesize(
        text="bir iki", voice=Voice.TR_MALE, output_path=tmp_path / "a.wav"
    )
    assert speech.duration_s == 0.8


@pytest.mark.req("C-01")
def test_factory_returns_mock_speech(settings: Settings) -> None:
    factory = AdapterFactory.from_settings(settings)
    assert isinstance(factory.speech_synthesizer(), MockSpeechSynthesizer)
