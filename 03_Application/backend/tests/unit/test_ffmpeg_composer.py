"""T4.5 — FFmpeg video birleştirici (FR-08b–e)."""

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from app.adapters.base import (
    AdapterTimeout,
    ComposeError,
    ComposeRequest,
    ComposeScene,
)
from app.adapters.factory import AdapterFactory
from app.adapters.faults import FaultInjector
from app.adapters.ffmpeg.composer import (
    SUBTITLE_CHUNK_LINES,
    TRANSITION_S,
    WIDTH,
    ZOOM_MAX,
    FfmpegVideoComposer,
    chunk_lengths,
    clip_filter,
    motion_filter,
    subtitle_chunks,
    xfade_offsets,
)
from app.adapters.mock.speech import MockSpeechSynthesizer
from app.adapters.mock.visual import MockVisualProvider, find_font
from app.config import Settings
from app.enums import VisualStyle, Voice

FONT = find_font(None)
NARRATIONS = (
    "Kış geldi, sıcak çikolata zamanı.",
    "İSTANBUL'un en ılık köşesinde şekerli bir mola.",
    "Bu hafta her bardakta bir kurabiye bizden.",
)
CTA = "Siparişler için profildeki linke tıklayın"


def _scenes(tmp_path: Path, count: int = 3) -> tuple[ComposeScene, ...]:
    faults = FaultInjector()
    tts = MockSpeechSynthesizer(faults)
    visual = MockVisualProvider(faults, FONT)
    scenes = []
    for i, text in enumerate(NARRATIONS[:count], start=1):
        image = visual.get_visual(
            description=f"Sahne {i}", style=VisualStyle.MINIMAL, output_path=tmp_path / f"{i}.png"
        )
        audio = tts.synthesize(text=text, voice=Voice.TR_FEMALE, output_path=tmp_path / f"{i}.wav")
        scenes.append(ComposeScene(image_path=image, audio_path=audio.path, subtitle=text))
    return tuple(scenes)


def _probe(path: Path) -> dict[str, Any]:
    out = subprocess.run(  # noqa: S603
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return dict(json.loads(out))


# --- gerçek FFmpeg ---


@pytest.mark.ffmpeg
@pytest.mark.req("FR-08")
def test_compose_real_video(tmp_path: Path) -> None:
    scenes = _scenes(tmp_path)
    expected = sum(len(n.split()) for n in NARRATIONS) * 0.4  # mock TTS (SRS 2.7)
    out = tmp_path / "cikti" / "video.mp4"
    video = FfmpegVideoComposer(FONT).compose(
        ComposeRequest(scenes=scenes, output_path=out, cta=CTA)
    )
    assert video.path == out
    assert out.is_file()
    info = _probe(out)
    v = next(s for s in info["streams"] if s["codec_type"] == "video")
    a = next(s for s in info["streams"] if s["codec_type"] == "audio")
    assert (v["codec_name"], v["width"], v["height"]) == ("h264", 1080, 1920)  # FR-08d
    assert v["r_frame_rate"] == "30/1"
    assert v["pix_fmt"] == "yuv420p"
    assert a["codec_name"] == "aac"
    assert "mp4" in info["format"]["format_name"]
    assert video.duration_s == pytest.approx(expected, abs=0.1)  # FR-08b, e
    assert video.duration_s == round(video.duration_s, 1)
    assert [p.name for p in out.parent.iterdir()] == ["video.mp4"]  # geçici kareler silindi


@pytest.mark.ffmpeg
@pytest.mark.req("FR-08")
def test_broken_audio_fails(tmp_path: Path) -> None:
    scenes = list(_scenes(tmp_path, 1))
    bad = tmp_path / "bozuk.wav"
    bad.write_bytes(b"not a wav file")
    scenes[0] = ComposeScene(scenes[0].image_path, bad, "x")
    with pytest.raises(ComposeError, match="ffprobe"):
        FfmpegVideoComposer(FONT).compose(
            ComposeRequest(scenes=tuple(scenes), output_path=tmp_path / "v.mp4")
        )


# --- kareler (altyazı ve CTA) ---


def _region_changed(a: Image.Image, b: Image.Image, box: tuple[int, int, int, int]) -> bool:
    return a.crop(box).tobytes() != b.crop(box).tobytes()


@pytest.mark.req("FR-08")
def test_frame_has_subtitle_and_cta_only_when_given(tmp_path: Path) -> None:
    scene = _scenes(tmp_path, 1)[0]
    composer = FfmpegVideoComposer(FONT)
    base = Image.open(scene.image_path).convert("RGB")
    plain = composer.render_frame(scene.image_path, "", None)
    with_sub = composer.render_frame(scene.image_path, NARRATIONS[0], None)
    with_cta = composer.render_frame(scene.image_path, NARRATIONS[0], CTA)
    bottom, top = (0, 1300, WIDTH, 1700), (0, 200, WIDTH, 500)
    assert plain.tobytes() == base.tobytes()
    assert _region_changed(base, with_sub, bottom)  # FR-08b altyazı
    assert not _region_changed(base, with_sub, top)
    assert _region_changed(with_sub, with_cta, top)  # FR-08c CTA
    assert composer.render_frame(scene.image_path, NARRATIONS[0], "  ").tobytes() == (
        with_sub.tobytes()
    )


@pytest.mark.req("FR-08")
def test_wrong_size_image_is_rejected(tmp_path: Path) -> None:
    small = tmp_path / "k.png"
    Image.new("RGB", (100, 100)).save(small)
    with pytest.raises(ComposeError, match="1080"):
        FfmpegVideoComposer(FONT).render_frame(small, "x", None)


@pytest.mark.req("FR-08")
def test_unreadable_image_is_rejected(tmp_path: Path) -> None:
    bad = tmp_path / "k.png"
    bad.write_bytes(b"x")
    with pytest.raises(ComposeError, match="okunamadı"):
        FfmpegVideoComposer(FONT).render_frame(bad, "x", None)
    with pytest.raises(ComposeError, match="okunamadı"):
        FfmpegVideoComposer(FONT).render_frame(tmp_path / "yok.png", "x", None)


# --- hata yolları (sahte çalıştırıcı) ---


class FakeRun:
    def __init__(self, *results: object) -> None:
        self.results = list(results)
        self.calls: list[list[str]] = []

    def __call__(self, args: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        self.calls.append(args)
        result = self.results.pop(0)
        if isinstance(result, BaseException):
            raise result
        assert isinstance(result, subprocess.CompletedProcess)
        return result


def _ok(stdout: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], 0, stdout, "")


@pytest.mark.req("FR-08")
def test_no_scenes_is_error(tmp_path: Path) -> None:
    with pytest.raises(ComposeError, match="sahne yok"):
        FfmpegVideoComposer(FONT).compose(ComposeRequest(scenes=(), output_path=tmp_path / "v"))


@pytest.mark.req("FR-08", "NFR-05")
def test_timeout_maps_to_adapter_timeout(tmp_path: Path) -> None:
    run = FakeRun(_ok("1.2"), subprocess.TimeoutExpired("ffmpeg", 600))
    composer = FfmpegVideoComposer(FONT, run=run, timeout_s=600)
    with pytest.raises(AdapterTimeout):
        composer.compose(ComposeRequest(scenes=_scenes(tmp_path, 1), output_path=tmp_path / "v"))


@pytest.mark.req("FR-08")
def test_ffmpeg_failure_reports_last_stderr_line(tmp_path: Path) -> None:
    failed = subprocess.CompletedProcess([], 1, "", "uyarı\nEncoder bulunamadı\n")
    run = FakeRun(_ok("1.2"), failed)
    composer = FfmpegVideoComposer(FONT, run=run)
    with pytest.raises(ComposeError, match="ffmpeg hata kodu 1: Encoder bulunamadı"):
        composer.compose(ComposeRequest(scenes=_scenes(tmp_path, 1), output_path=tmp_path / "v"))


@pytest.mark.req("FR-08")
def test_failure_without_stderr(tmp_path: Path) -> None:
    run = FakeRun(subprocess.CompletedProcess([], 2, "", ""))
    with pytest.raises(ComposeError, match="ffprobe hata kodu 2"):
        FfmpegVideoComposer(FONT, run=run).probe_duration(tmp_path / "x.wav")


@pytest.mark.req("FR-08")
def test_missing_binary(tmp_path: Path) -> None:
    run = FakeRun(FileNotFoundError())
    with pytest.raises(ComposeError, match="ffprobe bulunamadı"):
        FfmpegVideoComposer(FONT, run=run).probe_duration(tmp_path / "x.wav")


@pytest.mark.req("FR-08")
@pytest.mark.parametrize(("stdout", "seconds"), [("12.34\n", 12.3), ("4.05", 4.0), ("4.06", 4.1)])
def test_probe_rounds_to_tenth(tmp_path: Path, stdout: str, seconds: float) -> None:
    composer = FfmpegVideoComposer(FONT, run=FakeRun(_ok(stdout)))
    assert composer.probe_duration(tmp_path / "x") == seconds


@pytest.mark.req("FR-08")
def test_unparsable_probe_output(tmp_path: Path) -> None:
    composer = FfmpegVideoComposer(FONT, run=FakeRun(_ok("N/A")))
    with pytest.raises(ComposeError, match="süre okunamadı"):
        composer.probe_duration(tmp_path / "x")


@pytest.mark.req("FR-08")
def test_ffmpeg_command_shape(tmp_path: Path) -> None:
    run = FakeRun(_ok("1.2"), _ok("2.0"), _ok(), _ok("3.2"))
    composer = FfmpegVideoComposer(FONT, ffmpeg="ff", ffprobe="fp", run=run)
    scenes = _scenes(tmp_path, 2)
    video = composer.compose(ComposeRequest(scenes=scenes, output_path=tmp_path / "v.mp4"))
    assert video.duration_s == 3.2
    cmd = run.calls[2]
    assert cmd[0] == "ff"
    assert cmd[cmd.index("-c:v") + 1] == "libx264"
    assert cmd[cmd.index("-c:a") + 1] == "aac"
    assert cmd.count("-loop") == 4  # 2 görsel + 2 altyazı katmanı
    # ilk sahne geçiş süresi (0,4 sn) kadar uzun: geçişte ses kaymaz (T22.4). Altyazı ise
    # yalnızca konuşma boyunca: geçişte eski sahnenin yazısı görünmez (T25.1b)
    times = [cmd[i + 1] for i, a in enumerate(cmd) if a == "-t"]
    assert times == ["1.600", "2.000", "1.200", "2.000"]
    graph = cmd[cmd.index("-filter_complex") + 1]
    assert graph.count("overlay=format=auto:eof_action=pass") == 2
    assert "concat=n=2:v=0:a=1" in graph
    assert "xfade=transition=fade:duration=0.4:offset=1.200" in graph
    assert graph.count("zoompan") == 2


@pytest.mark.req("C-01")
def test_factory_returns_ffmpeg_composer(settings: Settings) -> None:
    factory = AdapterFactory.from_settings(settings)
    assert isinstance(factory.video_composer(), FfmpegVideoComposer)


# --- T22.4: hareket, geçiş, açılış klibi (FR-20(b)(c)) ---


@pytest.mark.req("FR-20")
def test_xfade_offsets_are_cumulative_scene_durations() -> None:
    assert xfade_offsets([1.2, 2.0, 3.0]) == [1.2, 3.2]
    assert xfade_offsets([4.0]) == []


@pytest.mark.req("FR-20")
def test_transition_is_at_most_half_a_second() -> None:
    assert 0 < TRANSITION_S <= 0.5


@pytest.mark.req("FR-20")
def test_motion_alternates_zoom_in_and_out() -> None:
    zoom_in, zoom_out = motion_filter(0, 3.0), motion_filter(1, 3.0)
    assert "zoompan" in zoom_in and "zoompan" in zoom_out
    assert "z='1+" in zoom_in
    assert f"z='{ZOOM_MAX}-" in zoom_out
    assert "s=1080x1920" in zoom_in


@pytest.mark.req("FR-20")
def test_clip_filter_fills_vertical_frame_and_freezes_last_frame() -> None:
    graph = clip_filter(4.5)
    assert "crop=1080:1920" in graph
    assert "tpad=stop_mode=clone:stop_duration=4.500" in graph


@pytest.mark.req("FR-20", "FR-08")
def test_opening_clip_replaces_first_image_and_its_audio_is_dropped(tmp_path: Path) -> None:
    run = FakeRun(_ok("1.2"), _ok("2.0"), _ok(), _ok("3.2"))
    composer = FfmpegVideoComposer(FONT, ffmpeg="ff", ffprobe="fp", run=run)
    clip = tmp_path / "klip.mp4"
    clip.write_bytes(b"x")
    request = ComposeRequest(
        scenes=_scenes(tmp_path, 2), output_path=tmp_path / "v.mp4", opening_clip=clip
    )
    composer.compose(request)
    cmd = run.calls[2]
    inputs = [cmd[i + 1] for i, a in enumerate(cmd) if a == "-i"]
    assert inputs[0] == str(clip)
    graph = cmd[cmd.index("-filter_complex") + 1]
    assert "tpad=stop_mode=clone" in graph
    assert "[0:a]" not in graph  # klibin sesi kullanılmaz (K-98)
    assert cmd.count("-loop") == 3  # 1 görsel + 2 katman (klip döngüye alınmaz)


@pytest.mark.ffmpeg
@pytest.mark.req("FR-20", "FR-08")
def test_compose_with_opening_clip_keeps_audio_length(tmp_path: Path) -> None:
    clip = tmp_path / "klip.mp4"
    subprocess.run(  # noqa: S603
        [  # noqa: S607
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "lavfi",
            "-i",
            "testsrc2=size=720x1280:rate=24:duration=1",
            "-f",
            "lavfi",
            "-i",
            "sine=f=440:d=1",
            "-shortest",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(clip),
        ],
        check=True,
    )
    scenes = _scenes(tmp_path)
    expected = sum(len(n.split()) for n in NARRATIONS) * 0.4
    out = tmp_path / "cikti" / "klipli.mp4"
    video = FfmpegVideoComposer(FONT).compose(
        ComposeRequest(scenes=scenes, output_path=out, cta=CTA, opening_clip=clip)
    )
    assert video.duration_s == pytest.approx(expected, abs=0.1)
    v = next(s for s in _probe(out)["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"], v["r_frame_rate"]) == (1080, 1920, "30/1")


# --- T22.8: konuşmayla ilerleyen kısa altyazı parçaları ---

LONG = (
    "Kış menümüz geldi: tarçınlı sıcak çikolata ve fırından yeni çıkmış çıtır börek. "
    "Her yudumda ve her lokmada içini ısıtacak bir lezzet seni bekliyor, hem de tam köşede."
)


@pytest.mark.req("FR-08", "FR-20")
def test_long_subtitle_is_split_into_short_chunks_in_order() -> None:
    composer = FfmpegVideoComposer(FONT)
    chunks = subtitle_chunks(LONG, composer.subtitle_font)
    assert len(chunks) >= 3
    assert " ".join(chunks).split() == LONG.split()  # kelime kaybı/sıra değişimi yok
    for chunk in chunks:
        assert len(composer.subtitle_lines(chunk)) <= SUBTITLE_CHUNK_LINES
    assert subtitle_chunks("Kısa cümle.", composer.subtitle_font) == ["Kısa cümle."]
    assert subtitle_chunks("  ", composer.subtitle_font) == [""]


@pytest.mark.req("FR-20")
def test_chunk_lengths_follow_text_length_and_sum_to_scene() -> None:
    lengths = chunk_lengths(["kısa", "çok daha uzun bir parça"], 3.0)
    assert sum(lengths) == pytest.approx(3.0, abs=0.001)
    assert lengths[0] < lengths[1]
    assert chunk_lengths(["tek"], 2.4) == [2.4]


@pytest.mark.req("FR-20")
def test_long_scene_gets_one_overlay_per_chunk(tmp_path: Path) -> None:
    run = FakeRun(_ok("6.0"), _ok("2.0"), _ok(), _ok("8.0"))
    composer = FfmpegVideoComposer(FONT, ffmpeg="ff", ffprobe="fp", run=run)
    first, second = _scenes(tmp_path, 2)
    scenes = (ComposeScene(first.image_path, first.audio_path, LONG), second)
    composer.compose(ComposeRequest(scenes=scenes, output_path=tmp_path / "v.mp4"))
    cmd = run.calls[2]
    parts = len(subtitle_chunks(LONG, composer.subtitle_font))
    assert cmd.count("-loop") == 2 + parts + 1
    graph = cmd[cmd.index("-filter_complex") + 1]
    assert f"concat=n={parts}:v=1:a=0" in graph
    audio_first = 2 + parts + 1  # görseller, katmanlar, sonra sesler
    assert f"[{audio_first}:a]" in graph and f"[{audio_first + 1}:a]" in graph


@pytest.mark.req("FR-08")
def test_cta_sentence_is_not_repeated_in_last_subtitle(tmp_path: Path) -> None:
    """T25.1b: son anlatım kapanış çağrısıyla bitiyorsa altyazıda tekrar yazılmaz (kutuda var)."""
    composer = FfmpegVideoComposer(FONT, ffmpeg="ff", ffprobe="fp", run=FakeRun())
    first, second = _scenes(tmp_path, 2)
    closing = ComposeScene(second.image_path, second.audio_path, f"Bu hafta indirim. {CTA}!")
    only_cta = ComposeScene(second.image_path, second.audio_path, CTA)
    for last, expected in ((closing, ["Bu hafta indirim."]), (only_cta, [""])):
        request = ComposeRequest(scenes=(first, last), output_path=tmp_path / "v.mp4", cta=CTA)
        _, _, texts = composer._prepare(request, tmp_path)
        assert texts[-1] == expected
        assert texts[0] == [first.subtitle]  # yalnızca son sahne
