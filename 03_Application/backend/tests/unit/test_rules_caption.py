"""T7.1 — Yayın metni doğrulayıcı (BR-07, SRS 1.4 "Yayın metni", 5.2 platform profilleri)."""

import pytest

from app.config import PlatformProfile
from app.rules.caption import (
    HASHTAG_COUNT,
    caption_errors,
    is_valid_hashtag,
    normalize_caption,
    publish_text,
)

YT = PlatformProfile(15, 60, 100, 30)
TT = PlatformProfile(15, 180, 2200, 30)
FEW = PlatformProfile(15, 60, 2200, 3)  # yapılandırılabilir azami hashtag (C-05)
BAD = "CAPTION_INVALID"


def tags(n: int) -> list[str]:
    return [f"#etiket{i}" for i in range(n)]


# --- hashtag deseni (denklik sınıfları + sınır: 1/49/50) ---


@pytest.mark.req("BR-07")
@pytest.mark.parametrize(
    "tag",
    ["#a", "#" + "a" * 49, "#kahve_2026", "#İstanbul", "#çayğüşöı", "#ÇAY", "#_", "#2026"],
)
def test_valid_hashtags(tag: str) -> None:
    assert is_valid_hashtag(tag)


@pytest.mark.req("BR-07")
@pytest.mark.parametrize(
    "tag",
    [
        "#",
        "#" + "a" * 50,
        "kahve",
        "##kahve",
        "#kahve sever",
        "#kahve-sever",
        "#kahve!",
        "#kahve\n",
        " #kahve",
        "",
        "#😀",
    ],
)
def test_invalid_hashtags(tag: str) -> None:
    assert not is_valid_hashtag(tag)


@pytest.mark.req("BR-07")
@pytest.mark.parametrize("value", [None, 5, ["#a"]])
def test_non_string_hashtag_is_invalid(value: object) -> None:
    assert not is_valid_hashtag(value)


# --- yayın metni ---


@pytest.mark.req("BR-07")
def test_publish_text_format() -> None:
    assert publish_text("Kış menümüz", ["#kahve", "#kış"]) == "Kış menümüz #kahve #kış"
    assert publish_text("Kış menümüz", []) == "Kış menümüz"


@pytest.mark.req("BR-07")
def test_normalize_strips_text_and_tags() -> None:
    assert normalize_caption("  Merhaba \n", [" #kahve "]) == ("Merhaba", ["#kahve"])


# --- açıklama uzunluğu ---


@pytest.mark.req("BR-07")
@pytest.mark.parametrize(("text", "ok"), [("", False), ("   ", False), ("a", True)])
def test_text_at_least_one_char(text: str, ok: bool) -> None:
    assert (caption_errors(text, [], TT) == {}) is ok
    if not ok:
        assert caption_errors(text, [], TT) == {"text": BAD}


@pytest.mark.req("BR-07")
@pytest.mark.parametrize(("length", "ok"), [(99, True), (100, True), (101, False)])
def test_youtube_publish_text_boundary(length: int, ok: bool) -> None:
    """YouTube 100: açıklama 90 + boşluk + '#' + hashtag gövdesi = toplam `length`."""
    tag = "#" + "k" * (length - 92)
    text = "a" * 90
    assert len(publish_text(text, [tag])) == length
    assert (caption_errors(text, [tag], YT) == {}) is ok
    if not ok:
        assert caption_errors(text, [tag], YT) == {"text": BAD}


@pytest.mark.req("BR-07")
@pytest.mark.parametrize(("length", "ok"), [(2199, True), (2200, True), (2201, False)])
def test_tiktok_text_only_boundary(length: int, ok: bool) -> None:
    assert (caption_errors("ç" * length, [], TT) == {}) is ok


# --- hashtag sayısı (0/30/31) ---


@pytest.mark.req("BR-07")
@pytest.mark.parametrize(
    ("count", "ok"), [(0, True), (1, True), (29, True), (30, True), (31, False)]
)
def test_hashtag_count_boundary(count: int, ok: bool) -> None:
    errors = caption_errors("Kış menümüz", tags(count), TT)
    assert (errors == {}) is ok
    if not ok:
        assert errors == {"hashtags": BAD}


@pytest.mark.req("BR-07")
def test_profile_max_hashtags_applies() -> None:
    assert HASHTAG_COUNT == (0, 30)
    assert caption_errors("a", tags(3), FEW) == {}
    assert caption_errors("a", tags(4), FEW) == {"hashtags": BAD}


# --- tek tek hashtag hataları ---


@pytest.mark.req("BR-07")
def test_invalid_tag_reported_by_index() -> None:
    errors = caption_errors("a", ["#iyi", "kötü", "#" + "x" * 50], TT)
    assert errors == {"hashtags.1": BAD, "hashtags.2": BAD}


@pytest.mark.req("BR-07")
@pytest.mark.parametrize(
    "pair",
    [("#Kahve", "#kahve"), ("#KAHVE", "#kahve"), ("#İstanbul", "#istanbul"), ("#IŞIK", "#ışık")],
)
def test_duplicate_case_insensitive(pair: tuple[str, str]) -> None:
    assert caption_errors("a", ["#çay", *pair], TT) == {"hashtags.2": BAD}


@pytest.mark.req("BR-07")
def test_turkish_dotless_i_is_not_duplicate_of_i() -> None:
    """Türkçede 'ı' ile 'i' farklı harflerdir: #kıyı ≠ #kiyi."""
    assert caption_errors("a", ["#kıyı", "#kiyi"], TT) == {}


@pytest.mark.req("BR-07")
@pytest.mark.parametrize("value", [None, "#kahve", {"a": 1}, 3])
def test_hashtags_must_be_a_list(value: object) -> None:
    assert caption_errors("a", value, TT) == {"hashtags": BAD}


@pytest.mark.req("BR-07")
@pytest.mark.parametrize("value", [None, 5, ["a"]])
def test_text_must_be_a_string(value: object) -> None:
    assert caption_errors(value, [], TT) == {"text": BAD}


@pytest.mark.req("BR-07")
def test_all_errors_reported_together() -> None:
    errors = caption_errors("", ["#a", "#A", "yanlış", *tags(29)], YT)
    assert errors == {"text": BAD, "hashtags": BAD, "hashtags.1": BAD, "hashtags.2": BAD}
