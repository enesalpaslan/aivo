"""T4.4 — Mock görsel: 1080×1920 PNG, stile göre renk, Türkçe karakterli metin."""

from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageDraw, ImageFont

from app.adapters.base import AdapterKind, AdapterTimeout, AdapterUnavailable
from app.adapters.factory import AdapterFactory
from app.adapters.faults import FaultInjector
from app.adapters.mock.visual import (
    BADGE_BOTTOM,
    FONT_SIZE,
    PALETTES,
    FontNotFound,
    MockVisualProvider,
    find_font,
    visual_subject,
)
from app.adapters.text_layout import MAX_LINES, wrap
from app.config import Settings, TextFault
from app.enums import VisualStyle
from tests.conftest import make_settings

FONT = find_font(None)
DESC = "Elif'in Kahvecisi — sahne 1: Işık, ılık süt, çikolata ve şeker; İSTANBUL'un en güzel köşesi"


def _visual(faults: FaultInjector, tmp_path: Path, style: VisualStyle, name: str = "g.png") -> Path:
    return MockVisualProvider(faults, FONT).get_visual(
        description=DESC, style=style, output_path=tmp_path / name
    )


def _hex(rgb: tuple[int, ...]) -> str:
    return "#{:02X}{:02X}{:02X}".format(*rgb[:3])


@pytest.mark.req("C-01")
@pytest.mark.parametrize("style", list(VisualStyle))
def test_png_size_and_style_colors(
    faults: FaultInjector, tmp_path: Path, style: VisualStyle
) -> None:
    path = _visual(faults, tmp_path, style)
    with Image.open(path) as image:
        assert (image.format, image.size, image.mode) == ("PNG", (1080, 1920), "RGB")
        assert _hex(image.getpixel((5, 5))) == PALETTES[style].background  # type: ignore[arg-type]
        colors = {_hex(c) for _, c in image.getcolors(maxcolors=100_000) or []}
        assert PALETTES[style].text in colors  # metin çizildi


@pytest.mark.req("C-01")
def test_styles_differ_and_output_is_deterministic(faults: FaultInjector, tmp_path: Path) -> None:
    a = _visual(faults, tmp_path, VisualStyle.MINIMAL, "a.png").read_bytes()
    b = _visual(faults, tmp_path, VisualStyle.MINIMAL, "b.png").read_bytes()
    c = _visual(faults, tmp_path, VisualStyle.REALISTIC, "c.png").read_bytes()
    assert a == b
    assert a != c


@pytest.mark.req("C-01")
@pytest.mark.parametrize("char", list("ğĞşŞıİçÇöÖüÜ"))
def test_font_has_turkish_glyphs(char: str) -> None:
    """Glifi olmayan karakter .notdef kutusu olarak çizilir; Türkçe harfler kutu olmamalı."""
    font = ImageFont.truetype(str(FONT), FONT_SIZE)

    def render(text: str) -> Image.Image:
        image = Image.new("L", (120, 120))
        ImageDraw.Draw(image).text((10, 10), text, font=font, fill=255)
        return image

    notdef = render("\U000e0000")
    assert ImageChops.difference(render(char), notdef).getbbox() is not None


@pytest.mark.req("C-01")
def test_wrap_breaks_lines_and_long_words() -> None:
    font = ImageFont.truetype(str(FONT), FONT_SIZE)
    lines = wrap("kısa " + "k" * 80 + " son", font, 900)
    assert lines[0] == "kısa"
    assert lines[-1].endswith("son")
    assert all(font.getlength(line) <= 900 for line in lines)
    assert "".join(lines[1:-1]) + lines[-1].removesuffix(" son").removesuffix("son") == "k" * 80


@pytest.mark.req("C-01")
def test_wrap_limits_line_count() -> None:
    font = ImageFont.truetype(str(FONT), FONT_SIZE)
    lines = wrap(" ".join(["uzunkelime"] * 200), font, 900)
    assert len(lines) == MAX_LINES
    assert lines[-1].endswith("…")


@pytest.mark.req("C-01")
def test_empty_description_draws_only_background_and_badge(
    faults: FaultInjector, tmp_path: Path
) -> None:
    path = MockVisualProvider(faults, FONT).get_visual(
        description="  ", style=VisualStyle.MINIMAL, output_path=tmp_path / "x" / "bos.png"
    )
    with Image.open(path) as image:
        body = image.crop((0, BADGE_BOTTOM, 1080, 1920))
        assert body.getcolors() == [(1080 * (1920 - BADGE_BOTTOM), (245, 245, 245))]


@pytest.mark.req("C-01")
def test_trial_visual_is_labeled(faults: FaultInjector, tmp_path: Path) -> None:
    """§4.1: deneme modundaki örnek görsel "Deneme modu" diye etiketlenir (T22.8)."""
    path = _visual(faults, tmp_path, VisualStyle.REALISTIC)
    with Image.open(path) as image:
        badge = image.crop((0, 0, 1080, BADGE_BOTTOM))
        assert len(badge.getcolors(maxcolors=100_000) or []) > 1


@pytest.mark.req("C-01")
@pytest.mark.parametrize(
    ("description", "subject"),
    [
        (DESC, "Elif'in Kahvecisi"),
        (
            "barista latte dökerken — yakın çekim; sabah ışığı; renkler: krem",
            "barista latte dökerken",
        ),
        ("sade tanım", "sade tanım"),
    ],
)
def test_visual_shows_only_subject(description: str, subject: str) -> None:
    """Kamera/ışık ayrıntısı ve anlatım kopyası görsele yazılmaz (altyazıyla çift metin olmasın)."""
    assert visual_subject(description) == subject


@pytest.mark.req("C-01", "NFR-05")
@pytest.mark.parametrize(
    ("fault", "error"),
    [(TextFault.TIMEOUT, AdapterTimeout), (TextFault.SERVER_ERROR, AdapterUnavailable)],
)
def test_injected_errors(
    faults: FaultInjector, tmp_path: Path, fault: TextFault, error: type[Exception]
) -> None:
    faults.set_text(AdapterKind.VISUAL, fault)
    with pytest.raises(error):
        _visual(faults, tmp_path, VisualStyle.MINIMAL)
    assert not (tmp_path / "g.png").exists()


@pytest.mark.req("C-01", "NFR-05")
def test_invalid_output_has_wrong_size(faults: FaultInjector, tmp_path: Path) -> None:
    faults.set_text(AdapterKind.VISUAL, TextFault.INVALID_OUTPUT)
    with Image.open(_visual(faults, tmp_path, VisualStyle.MINIMAL)) as image:
        assert image.size == (100, 100)


@pytest.mark.req("C-01")
def test_banned_word_fault_has_no_effect(faults: FaultInjector, tmp_path: Path) -> None:
    normal = _visual(faults, tmp_path, VisualStyle.MINIMAL, "a.png").read_bytes()
    faults.set_text(AdapterKind.VISUAL, TextFault.BANNED_WORD)
    assert _visual(faults, tmp_path, VisualStyle.MINIMAL, "b.png").read_bytes() == normal


# --- font bulma ---


@pytest.mark.req("C-01")
def test_configured_font_is_used(tmp_path: Path) -> None:
    font = tmp_path / "f.ttf"
    font.write_bytes(FONT.read_bytes())
    assert find_font(font) == font


@pytest.mark.req("C-01")
def test_missing_configured_font_is_error(tmp_path: Path) -> None:
    with pytest.raises(FontNotFound, match="FONT_PATH"):
        find_font(tmp_path / "yok.ttf")


@pytest.mark.req("C-01")
def test_first_existing_candidate_wins(tmp_path: Path) -> None:
    second = tmp_path / "b.ttf"
    second.write_bytes(b"x")
    assert find_font(None, (tmp_path / "a.ttf", second)) == second


@pytest.mark.req("C-01")
def test_no_font_found_is_error(tmp_path: Path) -> None:
    with pytest.raises(FontNotFound, match="fonts-dejavu-core"):
        find_font(None, (tmp_path / "a.ttf",))


@pytest.mark.req("C-01")
def test_font_path_setting(tmp_path: Path) -> None:
    assert make_settings(tmp_path, font_path="").font_path is None
    assert make_settings(tmp_path, font_path=str(FONT)).font_path == FONT


@pytest.mark.req("C-01")
def test_factory_returns_mock_visual(settings: Settings) -> None:
    assert isinstance(AdapterFactory.from_settings(settings).visual_provider(), MockVisualProvider)


@pytest.mark.req("C-01")
def test_wrap_long_first_word() -> None:
    font = ImageFont.truetype(str(FONT), FONT_SIZE)
    lines = wrap("Ş" * 60, font, 900)
    assert len(lines) > 1
    assert "".join(lines) == "Ş" * 60
    assert all(line and font.getlength(line) <= 900 for line in lines)
