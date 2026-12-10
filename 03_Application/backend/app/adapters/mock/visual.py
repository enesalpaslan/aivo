"""Mock görsel sağlayıcı (SRS 6.3, T4.4).

1080×1920 PNG: zemin rengi görsel stile göre, ortada görsel tanımı metni.
Türkçe karakter için sistemde TrueType font gerekir (Pillow'un gömülü fontunda
ğ/ş/İ yok): `FONT_PATH` ya da bilinen sistem yolları (macOS Arial, Linux DejaVu).
Hata enjeksiyonu: zaman aşımı/5xx fırlatılır; INVALID_OUTPUT yanlış boyutlu
(100×100) görsel yazar; BANNED_WORD görsele uygulanmaz.
"""

from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from app.adapters.base import AdapterKind
from app.adapters.faults import FaultInjector
from app.config import TextFault
from app.enums import VisualStyle

WIDTH, HEIGHT = 1080, 1920
MARGIN = 90
FONT_SIZE = 64
LINE_SPACING = 1.3
MAX_LINES = 14
INVALID_SIZE = (100, 100)

FONT_CANDIDATES = (
    Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("C:/Windows/Fonts/arialbd.ttf"),
)


class FontNotFound(RuntimeError):
    """Türkçe karakterleri gösterebilecek font bulunamadı (kurulum/yapılandırma hatası)."""


def find_font(configured: Path | None, candidates: tuple[Path, ...] = FONT_CANDIDATES) -> Path:
    """`FONT_PATH` verilmişse o (yoksa hata); verilmemişse ilk bulunan sistem fontu."""
    if configured is not None:
        if not configured.is_file():
            raise FontNotFound(f"FONT_PATH dosyası bulunamadı: {configured}")
        return configured
    for path in candidates:
        if path.is_file():
            return path
    raise FontNotFound(
        "Türkçe karakterli font bulunamadı. .env'de FONT_PATH ile bir .ttf dosyası verin "
        "(Ubuntu: sudo apt install fonts-dejavu-core)."
    )


@dataclass(frozen=True)
class Palette:
    background: str
    text: str


PALETTES = {
    VisualStyle.REALISTIC: Palette("#2E4057", "#FFFFFF"),
    VisualStyle.ILLUSTRATION: Palette("#F4A259", "#1B1B1E"),
    VisualStyle.MINIMAL: Palette("#F5F5F5", "#222222"),
}


def wrap(text: str, font: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    """Kelime sınırından satırlara böler; satırdan uzun kelimeyi harf harf böler."""
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if font.getlength(candidate) <= max_width:
            current = candidate
            continue
        if current:
            lines.append(current)
        current = ""
        for char in word:
            if font.getlength(current + char) > max_width:
                lines.append(current)
                current = ""
            current += char
    if current:
        lines.append(current)
    if len(lines) > MAX_LINES:
        lines = [*lines[: MAX_LINES - 1], lines[MAX_LINES - 1] + "…"]
    return lines


class MockVisualProvider:
    def __init__(self, faults: FaultInjector, font_path: Path) -> None:
        self._faults = faults
        self._font = ImageFont.truetype(str(font_path), FONT_SIZE)

    def get_visual(self, *, description: str, style: VisualStyle, output_path: Path) -> Path:
        fault = self._faults.text_fault(AdapterKind.VISUAL)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        palette = PALETTES[style]
        if fault is TextFault.INVALID_OUTPUT:
            Image.new("RGB", INVALID_SIZE, palette.background).save(output_path, "PNG")
            return output_path

        image = Image.new("RGB", (WIDTH, HEIGHT), palette.background)
        draw = ImageDraw.Draw(image)
        lines = wrap(description, self._font, WIDTH - 2 * MARGIN)
        line_height = int(FONT_SIZE * LINE_SPACING)
        y = (HEIGHT - line_height * len(lines)) // 2
        for line in lines:
            x = (WIDTH - self._font.getlength(line)) / 2
            draw.text((x, y), line, font=self._font, fill=palette.text)
            y += line_height
        image.save(output_path, "PNG")
        return output_path
