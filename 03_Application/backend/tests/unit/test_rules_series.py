"""T11.1 — seri girdi kuralları (FR-16a, BR-14, BR-02, BR-18; K-46): sınır değer, denklik."""

from typing import Any

import pytest

from app.config import DEFAULT_PLATFORM_PROFILES, load_platform_profiles
from app.enums import Platform
from app.rules.series import (
    NAME_LENGTH,
    PILLAR_LENGTH,
    normalize_days,
    valid_time,
    validate_series_input,
)

PROFILES = load_platform_profiles(DEFAULT_PLATFORM_PROFILES)
pytestmark = pytest.mark.req("FR-16")

VALID: dict[str, Any] = {
    "name": "Demleme ipuçları",
    "pillar": "Kahve demleme ipuçları",
    "days": ["TUE", "FRI"],
    "time": "18:00",
    "language": "TR",
    "voice": "TR_FEMALE",
    "visual_style": "MINIMAL",
    "target_duration": 45,
    "approval_mode": "MANUAL_APPROVAL",
}


def errors(platform: Platform | None = Platform.INSTAGRAM_REELS, **over: Any) -> dict[str, str]:
    return validate_series_input({**VALID, **over}, platform, PROFILES)


def test_valid_input_has_no_errors() -> None:
    assert errors() == {}


@pytest.mark.req("BR-14")
@pytest.mark.parametrize(
    ("days", "ok"),
    [
        ([], False),  # 0 gün
        (["MON"], True),  # 1 gün
        (["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"], True),  # 7 gün
        (["MON", "MON"], False),  # tekrar
        (["mon"], False),
        (["XYZ"], False),
        ([1], False),
        ("MON", False),
        (None, False),
    ],
)
def test_days(days: Any, ok: bool) -> None:
    assert ("days" not in errors(days=days)) is ok


def test_days_are_normalized_to_week_order() -> None:
    assert normalize_days(["SUN", "MON", "FRI"]) == ["MON", "FRI", "SUN"]


@pytest.mark.req("BR-14")
@pytest.mark.parametrize(
    ("value", "ok"),
    [
        ("00:00", True),
        ("23:59", True),
        ("18:00", True),
        ("24:00", False),
        ("23:60", False),
        ("9:00", False),
        ("09:0", False),
        ("09:00:00", False),
        ("18.00", False),
        (" 18:00", False),
        ("", False),
        (1800, False),
        (None, False),
    ],
)
def test_time_format(value: Any, ok: bool) -> None:
    assert valid_time(value) is ok
    assert ("time" not in errors(time=value)) is ok


@pytest.mark.req("BR-02")
@pytest.mark.parametrize(
    ("platform", "duration", "ok"),
    [
        (Platform.YOUTUBE_SHORTS, 14, False),
        (Platform.YOUTUBE_SHORTS, 15, True),
        (Platform.YOUTUBE_SHORTS, 60, True),
        (Platform.YOUTUBE_SHORTS, 61, False),
        (Platform.INSTAGRAM_REELS, 90, True),
        (Platform.INSTAGRAM_REELS, 91, False),
        (Platform.TIKTOK, 180, True),
        (Platform.TIKTOK, 181, False),
        (Platform.TIKTOK, 30.0, False),
        (Platform.TIKTOK, "30", False),
        (Platform.TIKTOK, True, False),
    ],
)
def test_duration_bounded_by_account_platform(platform: Platform, duration: Any, ok: bool) -> None:
    assert ("target_duration" not in errors(platform, target_duration=duration)) is ok


def test_unknown_account_checks_only_lower_bound() -> None:
    """Hesap geçersizse platform bilinmez: süre yalnızca alt sınıra göre (K-25 ile aynı)."""
    assert "target_duration" not in errors(None, target_duration=170)
    assert "target_duration" in errors(None, target_duration=14)


@pytest.mark.req("BR-18")
@pytest.mark.parametrize(
    ("language", "voice", "ok"),
    [
        ("TR", "TR_MALE", True),
        ("EN", "EN_FEMALE", True),
        ("TR", "EN_MALE", False),
        ("EN", "TR_FEMALE", False),
    ],
)
def test_voice_language(language: str, voice: str, ok: bool) -> None:
    assert ("voice" not in errors(language=language, voice=voice)) is ok


@pytest.mark.parametrize(
    ("field", "length", "ok"),
    [
        ("name", NAME_LENGTH[0] - 1, False),
        ("name", NAME_LENGTH[0], True),
        ("name", NAME_LENGTH[1], True),
        ("name", NAME_LENGTH[1] + 1, False),
        ("pillar", PILLAR_LENGTH[0] - 1, False),
        ("pillar", PILLAR_LENGTH[0], True),
        ("pillar", PILLAR_LENGTH[1], True),
        ("pillar", PILLAR_LENGTH[1] + 1, False),
    ],
)
def test_text_lengths_after_trim(field: str, length: int, ok: bool) -> None:
    assert (field not in errors(**{field: "  " + "a" * length + "  "})) is ok


@pytest.mark.parametrize("field", ["name", "pillar"])
def test_text_must_be_string(field: str) -> None:
    assert field in errors(**{field: 123})


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("language", "DE"),
        ("visual_style", "CARTOON"),
        ("approval_mode", "AUTO"),
        ("approval_mode", None),
    ],
)
def test_enums(field: str, value: Any) -> None:
    assert field in errors(**{field: value})


def test_all_errors_returned_together() -> None:
    assert set(errors(name="", days=[], time="25:00", voice="EN_MALE")) == {
        "name",
        "days",
        "time",
        "voice",
    }
