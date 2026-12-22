"""Trend kuralları (BR-20, BR-21, BR-22, FR-23d; saf fonksiyonlar, T24.1)."""

from datetime import UTC, datetime, timedelta

import pytest

from app.errors import AppError
from app.rules.trends import (
    IdeaDraft,
    VideoCandidate,
    analysis_is_valid,
    daily_average_views,
    ensure_can_start,
    idea_problems,
    is_eligible,
    istanbul_day_bounds,
    select_sources,
)

NOW = datetime(2026, 12, 22, 9, 0, tzinfo=UTC)  # İstanbul 12:00


def video(vid: str = "v1", **over: object) -> VideoCandidate:
    base: dict[str, object] = {
        "platform_video_id": vid,
        "title": "Kahve demleme sırrı",
        "channel": "Barista Ali",
        "duration_s": 45,
        "views": 5000,
        "published_at": NOW - timedelta(days=5),
        "thumbnail_url": "https://i.ytimg.com/vi/x/hq.jpg",
        "is_public": True,
        "language": "tr",
    }
    base.update(over)
    return VideoCandidate(**base)  # type: ignore[arg-type]


# --- BR-21 ---------------------------------------------------------------------------


@pytest.mark.req("BR-21")
@pytest.mark.parametrize(
    ("today", "active", "code"),
    [
        (0, False, None),
        (2, False, None),  # sınırın bir altı
        (3, False, "TREND_LIMIT_EXCEEDED"),  # sınır
        (0, True, "TREND_REPORT_RUNNING"),
        (3, True, "TREND_REPORT_RUNNING"),  # ikisi birden: çalışan rapor önce bildirilir
    ],
)
def test_report_start_decision_table(today: int, active: bool, code: str | None) -> None:
    if code is None:
        ensure_can_start(reports_today=today, has_active=active)
        return
    with pytest.raises(AppError) as err:
        ensure_can_start(reports_today=today, has_active=active)
    assert err.value.code == code


@pytest.mark.req("BR-21")
def test_istanbul_day_bounds() -> None:
    late = datetime(2026, 12, 22, 21, 30, tzinfo=UTC)  # İstanbul 23 Aralık 00:30
    start, end = istanbul_day_bounds(late)
    assert start == datetime(2026, 12, 22, 21, 0, tzinfo=UTC)
    assert end - start == timedelta(days=1)


# --- BR-22 ---------------------------------------------------------------------------


@pytest.mark.req("BR-22")
@pytest.mark.parametrize(
    ("over", "eligible"),
    [
        ({}, True),
        ({"duration_s": 60}, True),
        ({"duration_s": 61}, False),
        ({"views": 1000}, True),
        ({"views": 999}, False),
        ({"published_at": NOW - timedelta(days=30)}, True),
        ({"published_at": NOW - timedelta(days=30, seconds=1)}, False),
        ({"published_at": NOW + timedelta(minutes=1)}, False),
        ({"is_public": False}, False),
        ({"language": "en"}, False),
        ({"language": "tr-TR"}, True),
        ({"language": None}, True),  # dil bilinmiyor: arama zaten TR ile sınırlı (VARSAYIM)
    ],
)
def test_source_eligibility(over: dict[str, object], eligible: bool) -> None:
    assert is_eligible(video(**over), started_at=NOW, language="TR") is eligible


@pytest.mark.req("BR-22")
@pytest.mark.parametrize(
    ("age", "expected"),
    [
        (timedelta(hours=5), 1200.0),  # 0 tam gün → max(1, 0) = 1
        (timedelta(days=1, hours=23), 1200.0),
        (timedelta(days=2), 600.0),
        (timedelta(days=4, hours=12), 300.0),
    ],
)
def test_daily_average_views(age: timedelta, expected: float) -> None:
    assert daily_average_views(1200, NOW - age, NOW) == expected


@pytest.mark.req("FR-23", "BR-22")
def test_select_sources_dedupes_filters_and_keeps_top_ten_by_daily_views() -> None:
    candidates = [video(f"v{i}", views=1000 + i * 100) for i in range(15)]
    candidates += [video("v14", views=99999), video("kisa", duration_s=90, views=10**6)]
    chosen = select_sources(candidates, started_at=NOW, language="TR")
    assert len(chosen) == 10
    assert [c.platform_video_id for c in chosen[:2]] == ["v14", "v13"]  # ilk görülen kalır
    assert "kisa" not in {c.platform_video_id for c in chosen}


# --- FR-23(d) -------------------------------------------------------------------------

ANALYSIS = {
    "topic": "Evde filtre kahve",
    "hook": "Bu hatayı herkes yapıyor",
    "style": "Hızlı kesmeler, yakın çekim",
    "visual": "Sıcak tonlar",
    "why": "Pratik bilgi ve merak uyandıran açılış",
}


@pytest.mark.req("FR-23")
@pytest.mark.parametrize(
    ("over", "valid"),
    [
        ({}, True),
        ({"why": "x" * 300}, True),
        ({"why": "x" * 301}, False),
        ({"hook": "   "}, False),
        ({"style": None}, False),
    ],
)
def test_analysis_fields_are_1_to_300_chars(over: dict[str, object], valid: bool) -> None:
    assert analysis_is_valid({**ANALYSIS, **over}) is valid


@pytest.mark.req("FR-23")
def test_analysis_missing_field_is_invalid() -> None:
    assert not analysis_is_valid({k: v for k, v in ANALYSIS.items() if k != "visual"})


# --- BR-20 ---------------------------------------------------------------------------


def idea(**over: object) -> IdeaDraft:
    base: dict[str, object] = {
        "title": "Moda Kahve'de 3 adımda filtre kahve",
        "hook": "Filtre kahven neden acı oluyor?",
        "outline": ["Öğütme", "Su sıcaklığı", "Demleme süresi"],
        "source_ids": ["v1"],
    }
    base.update(over)
    return IdeaDraft(**base)  # type: ignore[arg-type]


def problems(draft: IdeaDraft, banned: list[str] | None = None) -> list[str]:
    return idea_problems(
        draft,
        sources={"v1": ("Kahve demleme sırrı", "Barista Ali"), "v2": ("Latte art", "Kahve TV")},
        banned_words=banned or [],
    )


@pytest.mark.req("BR-20")
@pytest.mark.parametrize(
    ("over", "reason"),
    [
        ({}, None),
        ({"title": "x" * 100}, None),
        ({"title": "x" * 101}, "title"),
        ({"title": " "}, "title"),
        ({"hook": "x" * 200}, None),
        ({"hook": "x" * 201}, "hook"),
        ({"outline": ["a", "b"]}, "outline"),
        ({"outline": ["a"] * 8}, None),
        ({"outline": ["a"] * 9}, "outline"),
        ({"outline": ["a", "b", "x" * 201]}, "outline"),
        ({"outline": ["a", "b", ""]}, "outline"),
        ({"source_ids": []}, "sources"),
        ({"source_ids": ["yok"]}, "sources"),  # rapordaki bir videoya bağlı olmalı
        ({"title": "  KAHVE demleme SIRRI "}, "copied_title"),
        ({"hook": "Barista Ali gibi demle"}, "channel_name"),
        ({"outline": ["a", "b", "kahve tv tarzı kapanış"]}, "channel_name"),
        ({"title": "Barista Aliye özel"}, None),  # kelime içinde geçmesi kanal adı sayılmaz
    ],
)
def test_idea_validation_decision_table(over: dict[str, object], reason: str | None) -> None:
    result = problems(idea(**over))
    assert result == ([] if reason is None else [reason])


@pytest.mark.req("BR-20", "BR-13")
def test_idea_with_banned_word_is_invalid() -> None:
    assert problems(idea(hook="Ucuz kahvenin sırrı"), banned=["ucuz"]) == ["banned_word"]
