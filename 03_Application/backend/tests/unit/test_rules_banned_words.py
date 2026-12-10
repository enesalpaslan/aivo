"""BR-13 yasaklı kelime denetleyicisi: büyük/küçük harf duyarsız, kelime başı eşleşmesi."""

import pytest

from app.errors import AppError
from app.rules.banned_words import ensure_no_banned_words, find_violations


def _words(text: str, banned: list[str]) -> list[str]:
    return [v.word for v in find_violations(text, banned)]


@pytest.mark.req("BR-13")
@pytest.mark.parametrize(
    ("text", "hit"),
    [
        # SRS BR-13 örnekleri birebir
        ("ucuza", ["ucuza"]),
        ("ucuzluk", ["ucuzluk"]),
        ("en ucuz", ["ucuz"]),
        ("kucuz", []),
        # büyük/küçük harf
        ("UCUZ", ["UCUZ"]),
        ("Kahvelerimiz artık daha ucuza", ["ucuza"]),  # AC-12.5
    ],
)
def test_srs_examples(text: str, hit: list[str]) -> None:
    assert _words(text, ["ucuz"]) == hit


@pytest.mark.req("BR-13")
@pytest.mark.parametrize(
    ("text", "banned", "hit"),
    [
        ("İNDİRİM başladı", ["indirim"], ["İNDİRİM"]),
        ("indirim başladı", ["İndirim"], ["indirim"]),
        ("IŞIK", ["ışık"], ["IŞIK"]),
        ("ışıltı", ["IŞI"], ["ışıltı"]),
        ("ILIK süt", ["ilik"], []),  # I → ı, "ılık" ≠ "ilik"
        ("İlik", ["ılık"], []),
    ],
)
def test_turkish_case_rules(text: str, banned: list[str], hit: list[str]) -> None:
    assert _words(text, banned) == hit


@pytest.mark.req("BR-13")
@pytest.mark.parametrize(
    ("text", "hit"),
    [
        ("Çok ucuz!", ["ucuz"]),
        ("(ucuz)", ["ucuz"]),
        ('"ucuz"', ["ucuz"]),
        ("ucuz'a geldi", ["ucuz"]),  # kesme işareti kelimeyi ayırır
        ("süper-ucuz", ["ucuz"]),  # tire kelimeyi ayırır
        ("#ucuzkahve", ["ucuzkahve"]),  # hashtag de metindir (K-19)
        ("#kahve #ucuz", ["ucuz"]),
        ("ucuz.com", ["ucuz"]),
        ("3ucuz", []),  # rakamla başlayan kelime
        ("_ucuz", ["ucuz"]),  # alt çizgi ayırıcı
        ("ucuz ucuza UCUZLUK", ["ucuz", "ucuza", "UCUZLUK"]),
    ],
)
def test_punctuation_and_hashtags(text: str, hit: list[str]) -> None:
    assert _words(text, ["ucuz"]) == hit


@pytest.mark.req("BR-13")
def test_violation_positions_point_into_original_text() -> None:
    text = "İSTANBUL'da en UCUZA kahve"
    (v,) = find_violations(text, ["ucuz"])
    assert text[v.start : v.end] == "UCUZA"
    assert v.banned == "ucuz"


@pytest.mark.req("BR-13")
def test_multiple_banned_words_sorted_by_position() -> None:
    hits = find_violations("Bedava kahve, ucuz tatlı", ["ucuz", "bedava"])
    assert [(v.word, v.banned) for v in hits] == [("Bedava", "bedava"), ("ucuz", "ucuz")]


@pytest.mark.req("BR-13")
def test_banned_word_with_punctuation_inside() -> None:
    assert _words("Yeni e-ticaret sitemiz", ["e-ticaret"]) == ["e-ticaret"]
    assert _words("bee-ticaret", ["e-ticaret"]) == []


@pytest.mark.req("BR-13")
@pytest.mark.parametrize("banned", [[], [""], ["  "]])
def test_no_or_empty_banned_words(banned: list[str]) -> None:
    assert find_violations("her şey ucuz", banned) == []


@pytest.mark.req("BR-13")
def test_ensure_raises_with_field_names() -> None:
    with pytest.raises(AppError) as exc:
        ensure_no_banned_words(
            {"title": "Taze kahve", "scenes.1.narration": "Daha ucuza!"}, ["ucuz"]
        )
    assert exc.value.code == "BRAND_WORD_VIOLATION"
    assert exc.value.fields == {"scenes.1.narration": "BRAND_WORD_VIOLATION"}


@pytest.mark.req("BR-13")
def test_ensure_passes_clean_text() -> None:
    ensure_no_banned_words({"title": "Taze kahve"}, ["ucuz"])
