"""Görsellere metin yerleştirme yardımcıları (mock görsel ve video altyazısı ortak kullanır)."""

from PIL import ImageFont

MAX_LINES = 14


def wrap(
    text: str, font: ImageFont.FreeTypeFont, max_width: int, max_lines: int = MAX_LINES
) -> list[str]:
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
    if len(lines) > max_lines:
        lines = [*lines[: max_lines - 1], lines[max_lines - 1] + "…"]
    return lines
