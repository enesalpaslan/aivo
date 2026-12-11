"""T9.4 — yayın listeleme (FR-13a): filtreler, sıralama, sayfalama, sahiplik."""

from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.enums import Platform, PostStatus
from app.errors import AppError
from app.services.posts import PAGE_SIZE, PostFilter, list_posts
from tests.unit.test_post_scheduling import World

BASE = datetime(2027, 1, 11, 9, 0, tzinfo=UTC)
pytestmark = pytest.mark.req("FR-13")


@pytest.fixture
def w(db: Session) -> World:
    return World(db)


def _labels(w: World, flt: PostFilter | None = None, page: int = 1) -> list[str]:
    return [p.caption_text for p in list_posts(w.db, w.user, flt or PostFilter(), page).items]


def _add(
    w: World,
    label: str,
    at: datetime = BASE,
    status: PostStatus = PostStatus.SCHEDULED,
    platform: Platform = Platform.YOUTUBE_SHORTS,
) -> None:
    w.post_at(w.account(platform), at, status, caption=label)


def test_newest_scheduled_first_and_20_per_page(w: World) -> None:
    """K-40: sıralama planlanan zamana göre en yeniden eskiye; eşitlikte id azalan."""
    for i in range(21):
        _add(w, f"p{i:02}", BASE + timedelta(hours=i))
    _add(w, "esit", BASE + timedelta(hours=20))
    assert PAGE_SIZE == 20
    first = list_posts(w.db, w.user, PostFilter(), 1)
    assert first.total == 22
    assert [p.caption_text for p in first.items][:3] == ["esit", "p20", "p19"]
    assert len(first.items) == 20
    assert _labels(w, page=2) == ["p01", "p00"]
    assert _labels(w, page=3) == []


def test_only_own_posts(w: World) -> None:
    _add(w, "benim")
    other = w.add_user("baska@x.test")
    w.post_at(w.account(user=other, handle="baska"), BASE, PostStatus.SCHEDULED, caption="onun")
    assert _labels(w) == ["benim"]
    assert list_posts(w.db, other, PostFilter(), 1).total == 1


def test_status_filter(w: World) -> None:
    _add(w, "plan")
    _add(w, "iptal", status=PostStatus.CANCELLED)
    assert _labels(w, PostFilter(status=PostStatus.CANCELLED)) == ["iptal"]


def test_platform_filter(w: World) -> None:
    _add(w, "yt")
    _add(w, "tt", platform=Platform.TIKTOK)
    assert _labels(w, PostFilter(platform=Platform.TIKTOK)) == ["tt"]


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (date(2027, 1, 11), date(2027, 1, 11), ["11-son", "11-ilk"]),
        (date(2027, 1, 12), None, ["12"]),
        (None, date(2027, 1, 10), ["10"]),
        (None, None, ["12", "11-son", "11-ilk", "10"]),
    ],
)
def test_scheduled_range_istanbul_days(
    w: World, start: date | None, end: date | None, expected: list[str]
) -> None:
    """K-40: tarih aralığı Europe/Istanbul takvim günü, iki uç dâhil (K-29 ile aynı)."""
    _add(w, "10", datetime(2027, 1, 10, 20, 59, tzinfo=UTC))  # İst. 10 Ocak 23:59
    _add(w, "11-ilk", datetime(2027, 1, 10, 21, 0, tzinfo=UTC))  # İst. 11 Ocak 00:00
    _add(w, "11-son", datetime(2027, 1, 11, 20, 59, tzinfo=UTC))  # İst. 11 Ocak 23:59
    _add(w, "12", datetime(2027, 1, 11, 21, 0, tzinfo=UTC))  # İst. 12 Ocak 00:00
    assert _labels(w, PostFilter(scheduled_from=start, scheduled_to=end)) == expected


def test_combined_filters(w: World) -> None:
    _add(w, "hedef", platform=Platform.TIKTOK, status=PostStatus.PUBLISHED)
    _add(w, "durum-farkli", platform=Platform.TIKTOK)
    _add(w, "platform-farkli", status=PostStatus.PUBLISHED)
    flt = PostFilter(status=PostStatus.PUBLISHED, platform=Platform.TIKTOK)
    assert _labels(w, flt) == ["hedef"]


def test_reversed_range_is_validation_error(w: World) -> None:
    with pytest.raises(AppError) as err:
        list_posts(w.db, w.user, PostFilter(date(2027, 1, 12), date(2027, 1, 11)), 1)
    assert (err.value.code, err.value.fields) == (
        "VALIDATION_ERROR",
        {"scheduled_to": "VALIDATION_ERROR"},
    )


def test_posts_whose_account_was_removed_are_listed(w: World) -> None:
    """K-36: hesap kaldırılsa da yayın geçmişi kalır (platform ve kullanıcı adı kopyası)."""
    post = w.post_at(w.account(), BASE, PostStatus.CANCELLED, caption="eski")
    post.social_account_id = None
    w.db.flush()
    assert _labels(w) == ["eski"]
