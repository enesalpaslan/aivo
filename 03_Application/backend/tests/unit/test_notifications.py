"""T1.8 — Bildirim servisi temeli (FR-13b, FR-13c)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.clock import FakeClock
from app.enums import NotificationType, Role
from app.models.user import User
from app.services.notifications import list_for_user, mark_read, notify, unread_count

T0 = datetime(2026, 6, 1, 10, 0, tzinfo=UTC)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(T0)


@pytest.fixture(autouse=True)
def _users(db: Session) -> None:
    """Bildirimler var olan kullanıcıya bağlıdır (yabancı anahtar, T2.1)."""
    db.add_all(
        User(id=i, email=f"u{i}@aivo.test", password_hash="-", role=Role.BUSINESS, created_at=T0)
        for i in (1, 2, 3)
    )
    db.commit()


@pytest.mark.req("FR-13")
def test_notification_types_match_srs_fr_13b() -> None:
    assert [t.value for t in NotificationType] == [
        "RENDER_SUCCEEDED",
        "RENDER_FAILED",
        "POST_PUBLISHED",
        "POST_FAILED",
        "POST_CANCELLED_BY_SYSTEM",
        "APPROVAL_REQUIRED",
        "POST_EXPIRED",
        "SERIES_RUN_SKIPPED",
        "SERIES_PAUSED_BY_SYSTEM",
        "ACCOUNT_RECONNECT_REQUIRED",  # v2.0 FR-22(b): "Hesabı yeniden bağlayın"
        "TREND_COMPLETED",  # v2.0 FR-23(g): rapor hazır (K-116)
        "TREND_FAILED",  # v2.0 FR-23(g)
    ]


@pytest.mark.req("FR-13")
def test_notify_creates_unread_notification_at_event_time(db: Session, clock: FakeClock) -> None:
    n = notify(db, clock, user_id=1, type=NotificationType.RENDER_SUCCEEDED, related_id=42)
    db.commit()
    assert n.id is not None
    assert (n.user_id, n.type, n.related_id) == (1, NotificationType.RENDER_SUCCEEDED, 42)
    assert n.created_at == T0  # olay anında oluşturulur (≤ 1 dk koşulu, FR-13b)
    assert n.read_at is None


@pytest.mark.req("FR-13")
@pytest.mark.parametrize("bad", ["RENDER_OK", "", "render_succeeded"])
def test_notify_rejects_unknown_type(db: Session, clock: FakeClock, bad: str) -> None:
    with pytest.raises(ValueError):
        notify(db, clock, user_id=1, type=bad, related_id=1)  # type: ignore[arg-type]


@pytest.mark.req("FR-13")
def test_notification_is_rolled_back_with_its_event(db: Session, clock: FakeClock) -> None:
    """Bildirim olayla aynı işlemde yazılır; olay geri alınırsa bildirim de kalmaz."""
    notify(db, clock, user_id=1, type=NotificationType.POST_FAILED, related_id=5)
    db.rollback()
    assert unread_count(db, user_id=1) == 0


@pytest.mark.req("FR-13")
def test_unread_count_is_per_user(db: Session, clock: FakeClock) -> None:
    for related in (1, 2, 3):
        notify(db, clock, user_id=1, type=NotificationType.POST_PUBLISHED, related_id=related)
    notify(db, clock, user_id=2, type=NotificationType.POST_PUBLISHED, related_id=9)
    db.commit()
    assert unread_count(db, user_id=1) == 3
    assert unread_count(db, user_id=2) == 1
    assert unread_count(db, user_id=3) == 0


@pytest.mark.req("FR-13")
def test_list_is_newest_first_and_only_own(db: Session, clock: FakeClock) -> None:
    old = notify(db, clock, user_id=1, type=NotificationType.RENDER_FAILED, related_id=1)
    clock.advance(timedelta(minutes=1))
    new = notify(db, clock, user_id=1, type=NotificationType.RENDER_SUCCEEDED, related_id=2)
    notify(db, clock, user_id=2, type=NotificationType.RENDER_SUCCEEDED, related_id=3)
    db.commit()
    assert [n.id for n in list_for_user(db, user_id=1)] == [new.id, old.id]


@pytest.mark.req("FR-13")
def test_list_ties_on_time_are_ordered_by_id_desc(db: Session, clock: FakeClock) -> None:
    a = notify(db, clock, user_id=1, type=NotificationType.POST_EXPIRED, related_id=1)
    b = notify(db, clock, user_id=1, type=NotificationType.POST_EXPIRED, related_id=2)
    db.commit()
    assert [n.id for n in list_for_user(db, user_id=1)] == [b.id, a.id]


@pytest.mark.req("FR-13")
def test_mark_selected_as_read(db: Session, clock: FakeClock) -> None:
    a = notify(db, clock, user_id=1, type=NotificationType.APPROVAL_REQUIRED, related_id=1)
    b = notify(db, clock, user_id=1, type=NotificationType.APPROVAL_REQUIRED, related_id=2)
    db.commit()
    clock.advance(timedelta(minutes=5))
    assert mark_read(db, clock, user_id=1, ids=[a.id]) == 1
    db.commit()
    db.refresh(a)
    assert a.read_at == T0 + timedelta(minutes=5)
    assert unread_count(db, user_id=1) == 1
    assert b.id is not None


@pytest.mark.req("FR-13", "NFR-04")
def test_mark_read_ignores_other_users_notifications(db: Session, clock: FakeClock) -> None:
    others = notify(db, clock, user_id=2, type=NotificationType.POST_FAILED, related_id=1)
    db.commit()
    assert mark_read(db, clock, user_id=1, ids=[others.id]) == 0
    assert unread_count(db, user_id=2) == 1


@pytest.mark.req("FR-13")
def test_mark_all_read_and_already_read_are_untouched(db: Session, clock: FakeClock) -> None:
    first = notify(db, clock, user_id=1, type=NotificationType.SERIES_RUN_SKIPPED, related_id=1)
    db.commit()
    mark_read(db, clock, user_id=1, ids=[first.id])
    db.commit()
    notify(db, clock, user_id=1, type=NotificationType.SERIES_PAUSED_BY_SYSTEM, related_id=2)
    db.commit()
    clock.advance(timedelta(hours=1))
    assert mark_read(db, clock, user_id=1) == 1  # yalnızca okunmamış olan
    db.commit()
    db.refresh(first)
    assert first.read_at == T0  # ilk okunma zamanı korunur
    assert unread_count(db, user_id=1) == 0


@pytest.mark.req("FR-13")
def test_mark_read_with_empty_list_changes_nothing(db: Session, clock: FakeClock) -> None:
    notify(db, clock, user_id=1, type=NotificationType.POST_CANCELLED_BY_SYSTEM, related_id=1)
    db.commit()
    assert mark_read(db, clock, user_id=1, ids=[]) == 0
    assert unread_count(db, user_id=1) == 1
