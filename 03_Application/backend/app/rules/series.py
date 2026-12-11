"""Seri girdi kuralları (FR-16a, BR-14, BR-02, BR-18; saf fonksiyonlar, K-46).

Hedef platform sosyal hesabın platformudur; hedef süre o platformun sınırlarıyla denetlenir.
Hesap geçersizse (platform bilinmiyorsa) süre yalnızca alt sınıra göre denetlenir (K-25).
Tüm hatalı alanlar tek yanıtta döner: {"alan": "VALIDATION_ERROR"}.
"""

import re
from collections.abc import Mapping
from typing import Any

from app.config import PlatformProfile
from app.enums import ApprovalMode, Language, Platform, VisualStyle, Voice, Weekday
from app.rules.project import valid_duration, voice_matches_language

NAME_LENGTH = (2, 80)
PILLAR_LENGTH = (3, 200)
TIME_PATTERN = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
WEEK_ORDER = list(Weekday)


def clean_text(value: object) -> str | None:
    return value.strip() if isinstance(value, str) else None


def _valid_text(value: object, bounds: tuple[int, int]) -> bool:
    text = clean_text(value)
    return text is not None and bounds[0] <= len(text) <= bounds[1]


def normalize_days(value: object) -> list[str] | None:
    """BR-14: en az 1, en çok 7 farklı gün; haftanın sırasına dizilir. Geçersizse None."""
    if not isinstance(value, list) or not value:
        return None
    if not all(isinstance(d, str) and d in set(Weekday) for d in value):
        return None
    if len(set(value)) != len(value):
        return None
    return [d.value for d in WEEK_ORDER if d.value in value]


def valid_time(value: object) -> bool:
    """BR-14: tek paylaşım saati, tam olarak SS:DD (00:00–23:59)."""
    return isinstance(value, str) and TIME_PATTERN.fullmatch(value) is not None


def validate_series_input(
    data: Mapping[str, Any],
    platform: Platform | None,
    profiles: Mapping[Platform, PlatformProfile],
) -> dict[str, str]:
    language, voice = data.get("language"), data.get("voice")
    checks = {
        "name": _valid_text(data.get("name"), NAME_LENGTH),
        "pillar": _valid_text(data.get("pillar"), PILLAR_LENGTH),
        "days": normalize_days(data.get("days")) is not None,
        "time": valid_time(data.get("time")),
        "language": language in set(Language),
        "voice": voice in set(Voice) and voice_matches_language(voice, language),
        "visual_style": data.get("visual_style") in set(VisualStyle),
        "target_duration": valid_duration(
            data.get("target_duration"), [platform] if platform else None, profiles
        ),
        "approval_mode": data.get("approval_mode") in set(ApprovalMode),
    }
    return {field: "VALIDATION_ERROR" for field, ok in checks.items() if not ok}
