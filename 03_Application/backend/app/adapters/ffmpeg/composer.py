"""Video birleştirici — gerçek FFmpeg (FR-08b–d, FR-20(b)(c), SRS 6.3; T4.5, T22.4).

Akış: her sahne görseline yavaş yakınlaşma/uzaklaşma (Ken Burns) uygulanır; altyazı
(sahne anlatımı) ve son sahnede kapanış çağrısı Pillow ile saydam katmanlara çizilir ve
hareketli görüntünün üstüne bindirilir (FFmpeg derlemesinde `drawtext` yok, K-23). Uzun
anlatım en fazla 2 satırlık parçalara bölünür; her parça, metin uzunluğuyla orantılı süre
ekranda kalır (konuşmayla birlikte ilerler, T22.8); geçiş payında altyazı gösterilmez ve son
anlatımdaki kapanış çağrısı cümlesi altyazıda tekrar edilmez (T25.1b).
İsteğe bağlı açılış klibi (FR-20(b)) ilk sahnenin görselinin yerine geçer; klibin kendi
sesi kullanılmaz (K-98), sahne süresine kısaltılır ya da son karesi dondurularak uzatılır.
Sahneler 0,4 sn'lik geçişle (xfade, FR-20(c) ≤ 0,5 sn) bağlanır: ses kaymasın diye her
sahnenin görüntüsü geçiş süresi kadar uzun tutulur, toplam süre seslerin toplamıdır
(FR-08b). Çıktı MP4, H.264 + AAC, 1080×1920, 30 fps (FR-08d). Gerçek süre ffprobe ile
0,1 sn hassasiyetle ölçülür (FR-08e).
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
SUBTITLE_SIZE, SUBTITLE_LINES = 56, 10
SUBTITLE_CHUNK_LINES = 2  # ekranda aynı anda en fazla 2 satır altyazı
TEXT_WIDTH = 1080 - 2 * (70 + 28)
# Alt boşluk: platform arayüzü (beğen, açıklama) altyazının üstüne binmesin.
SUBTITLE_BOTTOM = 260
CTA_SIZE, CTA_LINES, CTA_TOP = 56, 3, 220
PADDING = 28
SIDE = 70
TRANSITION_S = 0.4  # FR-20(c): en fazla 0,5 sn
ZOOM_MAX = 1.08  # Ken Burns: sahne boyunca en fazla %8 yakınlaşma

Runner = Callable[..., subprocess.CompletedProcess[str]]


def motion_filter(index: int, length_s: float) -> str:
    """Çift sahneler yakınlaşır, tek sahneler uzaklaşır (göz yorulmasın diye dönüşümlü).

    Görsel büyütülmeden zoompan uygulanır: 2 kat büyütme titremeyi azaltıyor ama render
    süresini ikiye katlıyordu (NFR-02: 60 sn video ≤ 120 sn).
    """
    frames = max(1, round(length_s * FPS))
    step = (ZOOM_MAX - 1) / frames
    zoom = f"1+{step:.6f}*on" if index % 2 == 0 else f"{ZOOM_MAX}-{step:.6f}*on"
    return (
        f"scale={WIDTH}:{HEIGHT},setsar=1,"
        f"zoompan=z='{zoom}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        f":d=1:s={WIDTH}x{HEIGHT}:fps={FPS}"
    )


def clip_filter(length_s: float) -> str:
    """Açılış klibi: 9:16'ya kırp, 30 fps, kısa kalırsa son kareyi dondur, sahne süresine kes."""
    return (
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,crop={WIDTH}:{HEIGHT},"
        f"setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration={length_s:.3f}"
    )


def subtitle_chunks(text: str, font: ImageFont.FreeTypeFont) -> list[str]:
    """Anlatımı en fazla 2 satırlık parçalara böler (kelime sırası korunur)."""
    lines = wrap(text, font, TEXT_WIDTH, max_lines=10_000)
    if not lines:
        return [""]
    step = SUBTITLE_CHUNK_LINES
    return [" ".join(lines[i : i + step]) for i in range(0, len(lines), step)]


def without_cta(subtitle: str, cta: str | None) -> str:
    """Son anlatım kapanış çağrısıyla bitiyorsa o cümle altyazıdan çıkar; çağrı zaten üstteki
    kutuda yazılı, iki kez görünmesin (T25.1b). Seslendirme değişmez."""
    key = (cta or "").strip().rstrip(".!?… ").strip()
    body = subtitle.strip().rstrip(".!?… ")
    if not key or not body.casefold().endswith(key.casefold()):
        return subtitle
    return body[: len(body) - len(key)].rstrip()


def chunk_lengths(chunks: list[str], total_s: float) -> list[float]:
    """Parça süreleri metin uzunluğuyla orantılı; toplamı sahne süresine eşit."""
    weights = [max(1, len(chunk)) for chunk in chunks]
    whole = sum(weights)
    lengths = [round(total_s * w / whole, 3) for w in weights[:-1]]
    return [*lengths, round(total_s - sum(lengths), 3)]


def xfade_offsets(durations: list[float]) -> list[float]:
    """k. geçişin başladığı an: ilk k+1 sahnenin ses süreleri toplamı."""
    offsets, total = [], 0.0
    for duration in durations[:-1]:
        total += duration
        offsets.append(round(total, 3))
    return offsets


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

    @property
    def subtitle_font(self) -> ImageFont.FreeTypeFont:
        return self._subtitle_font

    def subtitle_lines(self, text: str) -> list[str]:
        return wrap(text, self._subtitle_font, TEXT_WIDTH, SUBTITLE_LINES)

    def compose(self, request: ComposeRequest) -> ComposedVideo:
        if not request.scenes:
            raise ComposeError("sahne yok")
        request.output_path.parent.mkdir(parents=True, exist_ok=True)
        durations = [self.probe_duration(scene.audio_path) for scene in request.scenes]
        with tempfile.TemporaryDirectory(dir=request.output_path.parent) as tmp:
            visuals, overlays, texts = self._prepare(request, Path(tmp))
            self._ffmpeg_run(request, visuals, overlays, texts, durations)
        return ComposedVideo(request.output_path, self.probe_duration(request.output_path))

    def _prepare(
        self, request: ComposeRequest, tmp: Path
    ) -> tuple[list[Path], list[list[Path]], list[list[str]]]:
        """Sahne görsellerini doğrular; sahne başına altyazı parçası katmanlarını yazar."""
        last = len(request.scenes) - 1
        visuals: list[Path] = []
        overlays: list[list[Path]] = []
        texts: list[list[str]] = []
        for i, scene in enumerate(request.scenes):
            if i == 0 and request.opening_clip is not None:
                visuals.append(request.opening_clip)
            else:
                self._load(scene.image_path).close()
                visuals.append(scene.image_path)
            text = without_cta(scene.subtitle, request.cta) if i == last else scene.subtitle
            chunks = subtitle_chunks(text, self._subtitle_font)
            paths = []
            for j, chunk in enumerate(chunks):
                path = tmp / f"katman_{i + 1}_{j + 1}.png"
                self.render_overlay(chunk, request.cta if i == last else None).save(path)
                paths.append(path)
            overlays.append(paths)
            texts.append(chunks)
        return visuals, overlays, texts

    # --- kareler ---

    @staticmethod
    def _load(image_path: Path) -> Image.Image:
        try:
            with Image.open(image_path) as source:
                image = source.convert("RGBA")
        except (OSError, UnidentifiedImageError):
            raise ComposeError(f"görsel okunamadı: {image_path.name}") from None
        if image.size != (WIDTH, HEIGHT):
            raise ComposeError(f"görsel {WIDTH}×{HEIGHT} değil: {image.size}")
        return image

    def render_overlay(self, subtitle: str, cta: str | None) -> Image.Image:
        """Saydam katman: altta altyazı kutusu + (son sahnede) üstte kapanış çağrısı."""
        overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)
        text_width = TEXT_WIDTH
        lines = self.subtitle_lines(subtitle)
        if lines:
            bottom = HEIGHT - SUBTITLE_BOTTOM
            self._text_box(draw, lines, self._subtitle_font, bottom, (0, 0, 0, 170), from_top=False)
        if cta and cta.strip():
            cta_lines = wrap(cta, self._cta_font, text_width, CTA_LINES)
            self._text_box(draw, cta_lines, self._cta_font, CTA_TOP, (214, 79, 33, 235))
        return overlay

    def render_frame(self, image_path: Path, subtitle: str, cta: str | None) -> Image.Image:
        """Sahne görseli + katman (hareketsiz önizleme; kare testleri ve ilk kare için)."""
        image = self._load(image_path)
        return Image.alpha_composite(image, self.render_overlay(subtitle, cta)).convert("RGB")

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

    def _inputs(
        self,
        request: ComposeRequest,
        visuals: list[Path],
        overlays: list[list[Path]],
        lengths: list[float],
        parts: list[list[float]],
    ) -> list[str]:
        """Sıra: görseller/klip (0..n-1), altyazı parçası katmanları (sahne sırasıyla, m
        tane), sesler (n+m..)."""
        args: list[str] = []
        for i, visual in enumerate(visuals):
            if i == 0 and request.opening_clip is not None:
                args += ["-i", str(visual)]
            else:
                args += ["-loop", "1", "-framerate", str(FPS), "-t", f"{lengths[i]:.3f}"]
                args += ["-i", str(visual)]
        for paths, seconds in zip(overlays, parts, strict=True):
            for overlay, length in zip(paths, seconds, strict=True):
                args += ["-loop", "1", "-framerate", str(FPS), "-t", f"{length:.3f}"]
                args += ["-i", str(overlay)]
        for scene in request.scenes:
            args += ["-i", str(scene.audio_path)]
        return args

    @staticmethod
    def _graph(
        has_clip: bool, lengths: list[float], durations: list[float], parts: list[int]
    ) -> str:
        n = len(lengths)
        audio_start = n + sum(parts)
        chains = []
        for i, length in enumerate(lengths):
            move = clip_filter(length) if has_clip and i == 0 else motion_filter(i, length)
            first = n + sum(parts[:i])
            pads = "".join(f"[{first + j}:v]" for j in range(parts[i]))
            joined = f"concat=n={parts[i]}:v=1:a=0," if parts[i] > 1 else ""
            chains.append(
                f"[{i}:v]{move},trim=duration={length:.3f},setpts=PTS-STARTPTS[b{i}];"
                f"{pads}{joined}format=rgba[o{i}];"
                f"[b{i}][o{i}]overlay=format=auto:eof_action=pass,format=yuv420p[v{i}];"
                f"[{audio_start + i}:a]aresample=44100,aformat=channel_layouts=stereo[a{i}]"
            )
        video = "[v0]"
        for k, offset in enumerate(xfade_offsets(durations)):
            out = "[v]" if k == n - 2 else f"[x{k}]"
            chains.append(
                f"{video}[v{k + 1}]xfade=transition=fade:duration={TRANSITION_S}"
                f":offset={offset:.3f}{out}"
            )
            video = out
        if n == 1:
            chains.append("[v0]null[v]")
        audio = "".join(f"[a{i}]" for i in range(n))
        chains.append(f"{audio}concat=n={n}:v=0:a=1[a]")
        return ";".join(chains)

    def _ffmpeg_run(
        self,
        request: ComposeRequest,
        visuals: list[Path],
        overlays: list[list[Path]],
        texts: list[list[str]],
        durations: list[float],
    ) -> None:
        last = len(durations) - 1
        # Son sahne dışındakiler geçiş süresi kadar uzun: geçiş sırasında ses kaymaz.
        lengths = [d + (TRANSITION_S if i < last else 0.0) for i, d in enumerate(durations)]
        # Altyazı yalnızca konuşma boyunca; geçiş payında katman biter (eof_action=pass) ve
        # eski sahnenin yazısı yenisinin üstüne binmez (T25.1b).
        parts = [
            chunk_lengths(chunks, spoken) for chunks, spoken in zip(texts, durations, strict=True)
        ]
        graph = self._graph(
            request.opening_clip is not None, lengths, durations, [len(p) for p in parts]
        )
        args = [
            self._ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            *self._inputs(request, visuals, overlays, lengths, parts),
            "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-r", str(FPS),
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k",
            "-movflags", "+faststart", str(request.output_path),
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
