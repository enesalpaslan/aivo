"""Video birleştirici — gerçek FFmpeg (FR-08b–d, SRS 6.3; T4.5).

Akış: her sahne görseline altyazı (sahne anlatımı) ve son sahnede kapanış çağrısı
Pillow ile çizilir (bu FFmpeg derlemesinde `subtitles`/`drawtext` filtresi yok, K-23);
sonra tek FFmpeg çağrısı sahneleri sırayla birleştirir: her sahne, sesinin süresi
kadar gösterilir (FR-08b). Çıktı MP4, H.264 + AAC, 1080×1920, 30 fps (FR-08d).
Gerçek süre ffprobe ile 0,1 sn hassasiyetle ölçülür (FR-08e).
"""

import subprocess  # nosec B404 — sabit argüman listesi, kabuk yok
import tempfile
from collections.abc import Callable
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, UnidentifiedImageError

from app.adapters.base import (
    RENDER_TIMEOUT_S,
    AdapterTimeout,
    ComposedVideo,
    ComposeError,
    ComposeRequest,
)
from app.adapters.text_layout import wrap

WIDTH, HEIGHT, FPS = 1080, 1920, 30
SUBTITLE_SIZE, SUBTITLE_LINES = 48, 10
# Alt boşluk: platform arayüzü (beğen, açıklama) altyazının üstüne binmesin.
SUBTITLE_BOTTOM = 260
CTA_SIZE, CTA_LINES, CTA_TOP = 56, 3, 220
PADDING = 28
SIDE = 70

Runner = Callable[..., subprocess.CompletedProcess[str]]


class FfmpegVideoComposer:
    def __init__(
        self,
        font_path: Path,
        *,
        ffmpeg: str = "ffmpeg",
        ffprobe: str = "ffprobe",
        timeout_s: float = RENDER_TIMEOUT_S,
        run: Runner = subprocess.run,
    ) -> None:
        self._subtitle_font = ImageFont.truetype(str(font_path), SUBTITLE_SIZE)
        self._cta_font = ImageFont.truetype(str(font_path), CTA_SIZE)
        self._ffmpeg = ffmpeg
        self._ffprobe = ffprobe
        self._timeout_s = timeout_s
        self._run = run

    def compose(self, request: ComposeRequest) -> ComposedVideo:
        if not request.scenes:
            raise ComposeError("sahne yok")
        request.output_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=request.output_path.parent) as tmp:
            inputs: list[str] = []
            audio_inputs: list[str] = []
            last = len(request.scenes) - 1
            for i, scene in enumerate(request.scenes):
                frame = Path(tmp) / f"sahne_{i + 1}.png"
                self.render_frame(
                    scene.image_path, scene.subtitle, request.cta if i == last else None
                ).save(frame, "PNG")
                duration = self.probe_duration(scene.audio_path)
                inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{duration:.3f}"]
                inputs += ["-i", str(frame)]
                audio_inputs += ["-i", str(scene.audio_path)]
            self._ffmpeg_run([*inputs, *audio_inputs], len(request.scenes), request.output_path)
        return ComposedVideo(request.output_path, self.probe_duration(request.output_path))

    # --- kareler ---

    def render_frame(self, image_path: Path, subtitle: str, cta: str | None) -> Image.Image:
        """Sahne görseli + altta altyazı kutusu + (son sahnede) üstte kapanış çağrısı."""
        try:
            with Image.open(image_path) as source:
                image = source.convert("RGBA")
        except (OSError, UnidentifiedImageError):
            raise ComposeError(f"görsel okunamadı: {image_path.name}") from None
        if image.size != (WIDTH, HEIGHT):
            raise ComposeError(f"görsel {WIDTH}×{HEIGHT} değil: {image.size}")
        overlay = Image.new("RGBA", image.size, (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        text_width = WIDTH - 2 * (SIDE + PADDING)
        lines = wrap(subtitle, self._subtitle_font, text_width, SUBTITLE_LINES)
        if lines:
            bottom = HEIGHT - SUBTITLE_BOTTOM
            self._text_box(draw, lines, self._subtitle_font, bottom, (0, 0, 0, 170), from_top=False)
        if cta and cta.strip():
            cta_lines = wrap(cta, self._cta_font, text_width, CTA_LINES)
            self._text_box(draw, cta_lines, self._cta_font, CTA_TOP, (214, 79, 33, 235))
        return Image.alpha_composite(image, overlay).convert("RGB")

    @staticmethod
    def _text_box(
        draw: ImageDraw.ImageDraw,
        lines: list[str],
        font: ImageFont.FreeTypeFont,
        y: int,
        fill: tuple[int, int, int, int],
        *,
        from_top: bool = True,
    ) -> None:
        line_height = int(font.size * 1.3)
        height = line_height * len(lines) + 2 * PADDING
        top = y if from_top else y - height
        draw.rounded_rectangle((SIDE, top, WIDTH - SIDE, top + height), radius=24, fill=fill)
        text_y = top + PADDING
        for line in lines:
            x = (WIDTH - font.getlength(line)) / 2
            draw.text((x, text_y), line, font=font, fill=(255, 255, 255, 255))
            text_y += line_height

    # --- FFmpeg ---

    def _ffmpeg_run(self, inputs: list[str], count: int, output: Path) -> None:
        chains = [
            f"[{i}:v]scale={WIDTH}:{HEIGHT},setsar=1,fps={FPS},format=yuv420p[v{i}];"
            f"[{count + i}:a]aresample=44100,aformat=channel_layouts=stereo[a{i}]"
            for i in range(count)
        ]
        pairs = "".join(f"[v{i}][a{i}]" for i in range(count))
        graph = ";".join(chains) + f";{pairs}concat=n={count}:v=1:a=1[v][a]"
        args = [
            self._ffmpeg, "-y", "-hide_banner", "-loglevel", "error", *inputs,
            "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-r", str(FPS),
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", str(output),
        ]  # fmt: skip
        self._call(args, "ffmpeg")

    def probe_duration(self, path: Path) -> float:
        """Dosyanın süresi (sn), 0,1 sn hassasiyetle (FR-08e)."""
        args = [
            self._ffprobe, "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ]  # fmt: skip
        out = self._call(args, "ffprobe").stdout.strip()
        try:
            return round(float(out), 1)
        except ValueError:
            raise ComposeError(f"süre okunamadı: {path.name}") from None

    def _call(self, args: list[str], tool: str) -> subprocess.CompletedProcess[str]:
        try:
            result = self._run(
                args, capture_output=True, text=True, timeout=self._timeout_s, check=False
            )  # nosec B603 — kabuksuz, sabit program
        except subprocess.TimeoutExpired:
            raise AdapterTimeout(f"{tool} zaman aşımı") from None
        except FileNotFoundError:
            raise ComposeError(f"{tool} bulunamadı") from None
        if result.returncode != 0:
            detail = result.stderr.strip().splitlines()[-1:] or [""]
            raise ComposeError(f"{tool} hata kodu {result.returncode}: {detail[0][:200]}")
        return result
