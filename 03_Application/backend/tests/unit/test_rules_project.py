"""T5.2 — Proje girdi kuralları (FR-05, BR-01, BR-02, BR-18)."""

from typing import Any

import pytest

from app.config import DEFAULT_PLATFORM_PROFILES, load_platform_profiles
from app.enums import Platform
from app.rules.project import duration_bounds, validate_project_input

PROFILES = load_platform_profiles(DEFAULT_PLATFORM_PROFILES)
YT, TT, IG = "YOUTUBE_SHORTS", "TIKTOK", "INSTAGRAM_REELS"
VALID: dict[str, Any] = {
    "topic": "Kış için sıcak çikolata tarifimiz",
    "target_platforms": [YT, TT],
    "language": "TR",
    "voice": "TR_FEMALE",
    "visual_style": "MINIMAL",
    "target_duration": 30,
}


def errors(**override: Any) -> dict[str, str]:
    return validate_project_input({**VALID, **override}, PROFILES)


@pytest.mark.req("FR-05")
def test_valid_input_has_no_errors() -> None:
    assert errors() == {}


# BR-01 — sınır değerler (kırpma sonrası)
@pytest.mark.req("BR-01")
@pytest.mark.parametrize(
    ("topic", "ok"),
    [
        ("a" * 9, False),
        ("a" * 10, True),
        ("a" * 500, True),
        ("a" * 501, False),
        ("   " + "a" * 9 + "   ", False),  # kırpınca 9
        ("  " + "a" * 500 + "  ", True),  # kırpınca 500
        ("", False),
        (None, False),
        (12345678901, False),
    ],
)
def test_topic_length(topic: Any, ok: bool) -> None:
    assert ("topic" not in errors(topic=topic)) is ok


# FR-05 — platform sayısı 0/1/3/4, tekrar, tanımsız
@pytest.mark.req("FR-05")
@pytest.mark.parametrize(
    ("platforms", "ok"),
    [
        ([], False),
        ([TT], True),
        ([YT, TT, IG], True),
        ([YT, TT, IG, YT], False),
        ([TT, TT], False),
        (["FACEBOOK"], False),
        (TT, False),
        (None, False),
        ([1], False),
    ],
)
def test_platforms(platforms: Any, ok: bool) -> None:
    assert ("target_platforms" not in errors(target_platforms=platforms, target_duration=30)) is ok


# BR-02 — süre 14/15/en küçük azami/+1
@pytest.mark.req("BR-02")
@pytest.mark.parametrize(
    ("platforms", "duration", "ok"),
    [
        ([YT, TT], 14, False),
        ([YT, TT], 15, True),
        ([YT, TT], 60, True),
        ([YT, TT], 61, False),
        ([TT], 180, True),
        ([TT], 181, False),
        ([TT, IG], 90, True),
        ([TT, IG], 91, False),
        ([YT, TT, IG], 60, True),
        ([YT, TT, IG], 61, False),
    ],
)
def test_duration_bounds(platforms: list[str], duration: int, ok: bool) -> None:
    result = errors(target_platforms=platforms, target_duration=duration)
    assert ("target_duration" not in result) is ok


@pytest.mark.req("BR-02")
@pytest.mark.parametrize("duration", [30.5, 30.0, "30", True, None])
def test_duration_must_be_integer(duration: Any) -> None:
    assert "target_duration" in errors(target_duration=duration)


@pytest.mark.req("BR-02")
def test_duration_bounds_example() -> None:
    assert duration_bounds([Platform.YOUTUBE_SHORTS, Platform.TIKTOK], PROFILES) == (15, 60)


@pytest.mark.req("BR-02")
def test_invalid_platforms_only_flags_platforms() -> None:
    assert errors(target_platforms=[], target_duration=100) == {
        "target_platforms": "VALIDATION_ERROR"
    }
    assert "target_duration" in errors(target_platforms=[], target_duration=10)


# BR-18 — ses ve dil
@pytest.mark.req("BR-18")
@pytest.mark.parametrize(
    ("language", "voice", "ok"),
    [
        ("TR", "TR_FEMALE", True),
        ("TR", "TR_MALE", True),
        ("EN", "EN_FEMALE", True),
        ("EN", "EN_MALE", True),
        ("TR", "EN_FEMALE", False),
        ("EN", "TR_MALE", False),
        ("TR", "TR_ROBOT", False),
    ],
)
def test_voice_language(language: str, voice: str, ok: bool) -> None:
    assert ("voice" not in errors(language=language, voice=voice)) is ok


@pytest.mark.req("FR-05")
@pytest.mark.parametrize(("field", "value"), [("language", "DE"), ("visual_style", "ANIME")])
def test_enum_fields(field: str, value: str) -> None:
    assert field in errors(**{field: value})


@pytest.mark.req("FR-05")
def test_all_errors_returned_together() -> None:
    assert set(validate_project_input({}, PROFILES)) == {
        "topic",
        "target_platforms",
        "language",
        "voice",
        "visual_style",
        "target_duration",
    }
