"""T5.4 — Kendi senaryosunu girme kuralları (FR-06e, BR-13)."""

import pytest

from app.rules.script import (
    manual_banned_fields,
    manual_script,
    manual_script_errors,
    split_paragraphs,
)


def paragraphs(n: int, length: int = 60) -> str:
    return "\n\n".join(chr(ord("a") + i) * length for i in range(n))


@pytest.mark.req("FR-06")
def test_blank_lines_split_paragraphs() -> None:
    text = "  bir  \nbirin devamı\n\n\n \t \niki\n   \nüç  \n"
    assert split_paragraphs(text) == ["bir  \nbirin devamı", "iki", "üç"]


@pytest.mark.req("FR-06")
def test_leading_and_trailing_blank_lines_ignored() -> None:
    assert split_paragraphs("\n\n  \nbir\n\niki\n\n\n") == ["bir", "iki"]
    assert split_paragraphs("") == []
    assert split_paragraphs("tek paragraf\ndevam") == ["tek paragraf\ndevam"]


@pytest.mark.req("FR-06")
def test_windows_line_endings() -> None:
    assert split_paragraphs("bir\r\n\r\niki\r\n \r\nüç") == ["bir", "iki", "üç"]


@pytest.mark.req("FR-06")
def test_visual_is_first_200_chars() -> None:
    long = "k" * 250
    s = manual_script("  Başlık  ", f"{long}\n\nkısa paragraf\n\nüçüncü")
    assert s.title == "Başlık"
    assert s.scenes[0].narration == long
    assert s.scenes[0].visual_description == "k" * 200
    assert s.scenes[1].visual_description == "kısa paragraf"


def errors(title: object = "Kış menüsü", text: object = None) -> dict[str, str]:
    return manual_script_errors(title, paragraphs(3) if text is None else text)


@pytest.mark.req("FR-06")
def test_valid_manual_script() -> None:
    assert errors() == {}


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(("total", "ok"), [(49, False), (50, True), (1600, True), (1601, False)])
def test_text_length_boundaries(total: int, ok: bool) -> None:
    # 3 paragraf, 2 ayırıcı ("\n\n" = 4 karakter) → paragraf uzunlukları toplamı total-4
    base = (total - 4) // 3
    sizes = [base, base, total - 4 - 2 * base]
    text = "\n\n".join("x" * n for n in sizes)
    if max(sizes) > 300:  # paragraf sınırına takılmadan uzun metin: 8 paragraf
        per = (total - 14) // 8
        sizes = [per] * 7 + [total - 14 - 7 * per]
        text = "\n\n".join("x" * n for n in sizes)
    assert len(text) == total
    assert ("text" not in errors(text=text)) is ok


@pytest.mark.req("FR-06")
def test_text_length_measured_after_trim() -> None:
    text = "   " + "\n\n".join(["x" * 15, "x" * 15, "x" * 15]) + "   "  # kırpınca 49
    assert errors(text=text) == {"text": "VALIDATION_ERROR"}


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(("n", "ok"), [(2, False), (3, True), (8, True), (9, False)])
def test_paragraph_count(n: int, ok: bool) -> None:
    assert ("text" not in errors(text=paragraphs(n, length=60))) is ok


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(("length", "ok"), [(300, True), (301, False)])
def test_paragraph_length(length: int, ok: bool) -> None:
    text = "\n\n".join(["y" * length, "kısa ama yeterli", "üçüncü paragraf"])
    assert ("text" not in errors(text=text)) is ok


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(("length", "ok"), [(0, False), (1, True), (100, True), (101, False)])
def test_title_length(length: int, ok: bool) -> None:
    assert ("title" not in errors(title="b" * length)) is ok


@pytest.mark.req("FR-06")
def test_non_text_fields() -> None:
    assert manual_script_errors(None, 5) == {
        "title": "VALIDATION_ERROR",
        "text": "VALIDATION_ERROR",
    }
    assert manual_script_errors("Başlık", None) == {"text": "VALIDATION_ERROR"}


@pytest.mark.req("BR-13")
def test_banned_words_map_to_form_fields() -> None:
    """AC-12.5: "Kahvelerimiz artık daha ucuza" reddedilir."""
    s = manual_script("Ucuz menü", "Kahvelerimiz artık daha ucuza\n\nikinci\n\nüçüncü")
    assert manual_banned_fields(s, ["ucuz"]) == {
        "title": "BRAND_WORD_VIOLATION",
        "text": "BRAND_WORD_VIOLATION",
    }
    assert manual_banned_fields(manual_script("Menü", "a\n\nb\n\nc"), ["ucuz"]) == {}
