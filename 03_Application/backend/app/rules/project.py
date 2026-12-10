"""Proje oluşturma girdi kuralları (FR-05, BR-01, BR-02, BR-18; saf fonksiyonlar).

Tüm hatalı alanlar tek yanıtta döner: {"alan": "VALIDATION_ERROR"}.
Hedef sürenin üst sınırı seçilen platformların azami sürelerinin en küçüğüdür; platform
listesi geçersizse üst sınır hesaplanamaz; süre yalnızca alt sınıra göre denetlenir (K-25).
"""

from collections.abc import Mapping
from typing import Any

from app.config import PlatformProfile
from app.enums import Language, Platform, VisualStyle, Voice

TOPIC_LENGTH = (10, 500)
PLATFORM_COUNT = (1, 3)


def normalize_topic(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def valid_topic(value: object) -> bool:
    return TOPIC_LENGTH[0] <= len(normalize_topic(value)) <= TOPIC_LENGTH[1]


def parse_platforms(value: object) -> list[Platform] | None:
    """1–3 farklı, tanımlı platform; aksi hâlde None."""
    if not isinstance(value, list) or not all(isinstance(p, str) for p in value):
        return None
    if not PLATFORM_COUNT[0] <= len(value) <= PLATFORM_COUNT[1] or len(set(value)) != len(value):
        return None
    if not all(p in set(Platform) for p in value):
        return None
    return [Platform(p) for p in value]


def duration_bounds(
    platforms: list[Platform], profiles: Mapping[Platform, PlatformProfile]
) -> tuple[int, int]:
    """BR-02: [en büyük asgari süre, en küçük azami süre] — ör. {YT, TT} → (15, 60)."""
    return (
        max(profiles[p].min_duration_s for p in platforms),
        min(profiles[p].max_duration_s for p in platforms),
    )


def valid_duration(
    value: object,
    platforms: list[Platform] | None,
    profiles: Mapping[Platform, PlatformProfile],
) -> bool:
    """BR-02 tamsayı saniye (bool, ondalık — 30.0 dâhil — ve metin reddedilir; K-25).

    Platformlar geçersizse yalnızca alt sınır (tüm platformların asgarisi) denetlenir.
    """
    if not isinstance(value, int) or isinstance(value, bool):
        return False
    if platforms is None:
        return value >= min(p.min_duration_s for p in profiles.values())
    low, high = duration_bounds(platforms, profiles)
    return low <= value <= high


def voice_matches_language(voice: object, language: object) -> bool:
    """BR-18: TR_* sesler TR, EN_* sesler EN projesinde."""
    return str(voice).split("_", 1)[0] == str(language)


def validate_project_input(
    data: Mapping[str, Any], profiles: Mapping[Platform, PlatformProfile]
) -> dict[str, str]:
    platforms = parse_platforms(data.get("target_platforms"))
    language, voice = data.get("language"), data.get("voice")
    checks = {
        "topic": valid_topic(data.get("topic")),
        "target_platforms": platforms is not None,
        "language": language in set(Language),
        "voice": voice in set(Voice) and voice_matches_language(voice, language),
        "visual_style": data.get("visual_style") in set(VisualStyle),
        "target_duration": valid_duration(data.get("target_duration"), platforms, profiles),
    }
    return {field: "VALIDATION_ERROR" for field, ok in checks.items() if not ok}
