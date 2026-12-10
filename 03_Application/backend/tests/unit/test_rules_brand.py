"""BR-12 marka profili alan kuralları (sınır değer + denklik sınıfı)."""

from typing import Any

import pytest

from app.rules.brand import validate_brand_profile

VALID: dict[str, Any] = {
    "business_name": "Moda Kahve",
    "sector": "FOOD_BEVERAGE",
    "audience": "Kadıköy'de yaşayan ve çalışan 20–40 yaş kahve severler",
    "tone": "FRIENDLY",
    "cta": "Siparişler için profildeki linke tıklayın",
    "banned_words": ["ucuz"],
}


def _errors(**changes: Any) -> dict[str, str]:
    return validate_brand_profile({**VALID, **changes})


@pytest.mark.req("BR-12")
def test_moda_kahve_profile_is_valid() -> None:
    assert _errors() == {}


@pytest.mark.req("BR-12")
@pytest.mark.parametrize(("length", "ok"), [(1, False), (2, True), (80, True), (81, False)])
def test_business_name_length(length: int, ok: bool) -> None:
    assert ("business_name" not in _errors(business_name="M" * length)) is ok


@pytest.mark.req("BR-12")
@pytest.mark.parametrize(("length", "ok"), [(9, False), (10, True), (300, True), (301, False)])
def test_audience_length(length: int, ok: bool) -> None:
    assert ("audience" not in _errors(audience="k" * length)) is ok


@pytest.mark.req("BR-12")
@pytest.mark.parametrize(
    ("value", "ok"), [(None, True), ("", True), ("c" * 80, True), ("c" * 81, False)]
)
def test_cta_length(value: str | None, ok: bool) -> None:
    assert ("cta" not in _errors(cta=value)) is ok


@pytest.mark.req("BR-12")
@pytest.mark.parametrize(("count", "ok"), [(0, True), (50, True), (51, False)])
def test_banned_word_count(count: int, ok: bool) -> None:
    words = [f"ke{i:02d}" for i in range(count)]
    assert ("banned_words" not in _errors(banned_words=words)) is ok


@pytest.mark.req("BR-12")
@pytest.mark.parametrize(
    ("word", "ok"),
    [
        ("u", False),
        ("uc", True),
        ("u" * 30, True),
        ("u" * 31, False),
        ("taze kahve", False),  # AC-12.3: boşluk içeren
        ("taze\tkahve", False),
        ("İndirim", True),
    ],
)
def test_banned_word_rules(word: str, ok: bool) -> None:
    assert ("banned_words" not in _errors(banned_words=["ucuz", word])) is ok


@pytest.mark.req("BR-12")
@pytest.mark.parametrize(
    ("field", "value"),
    [("sector", "KAFE"), ("sector", ""), ("tone", "ANGRY"), ("tone", "friendly")],
)
def test_sector_and_tone_must_be_from_list(field: str, value: str) -> None:
    assert _errors(**{field: value}) == {field: "VALIDATION_ERROR"}


@pytest.mark.req("BR-12")
def test_lengths_are_measured_after_trimming() -> None:
    assert "business_name" in _errors(business_name="  M  ")
    assert "business_name" not in _errors(business_name="  MK ")


@pytest.mark.req("BR-12")
def test_all_errors_reported_together() -> None:
    assert set(
        _errors(business_name="M", audience="kısa", banned_words=["taze kahve"], tone="X")
    ) == {"business_name", "audience", "banned_words", "tone"}
