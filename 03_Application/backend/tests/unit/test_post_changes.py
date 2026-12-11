"""T9.3 — yayın iptali ve yeniden zamanlama (FR-11, BR-08; BR-05/BR-06 yeni zamanda)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.enums import Platform, PostStatus
from app.errors import AppError
from app.models.post import ScheduledPost
from app.services.posts import cancel_post, reschedule_post
from tests.unit.test_post_scheduling import World

AT = datetime(2027, 1, 11, 10, 0, tzinfo=UTC)  # planlanan: yarın 10:00
pytestmark = pytest.mark.req("FR-11")


@pytest.fixture
def w(db: Session) -> World:
    world = World(db)
    world.clock.set(datetime(2027, 1, 10, 9, 0, tzinfo=UTC))
    return world


def _post(w: World, status: PostStatus = PostStatus.SCHEDULED, at: datetime = AT) -> ScheduledPost:
    account = w.account()
    w.post_at(account, at, status)
    return w.db.query(ScheduledPost).order_by(ScheduledPost.id.desc()).first()  # type: ignore[return-value]


def _err(fn: object, *args: object) -> AppError:
    with pytest.raises(AppError) as err:
        fn(*args)  # type: ignore[operator]
    return err.value


# --- İptal ---------------------------------------------------------------------


def test_cancel_scheduled(w: World) -> None:
    """AC-09.1."""
    post = _post(w)
    assert cancel_post(w.db, w.clock, w.user, post.id).status is PostStatus.CANCELLED


@pytest.mark.req("BR-08")
@pytest.mark.parametrize(
    ("before", "ok"),
    [
        (timedelta(minutes=6), True),
        (timedelta(minutes=5), True),  # AC-09.2: 5 dk kala kabul
        (timedelta(minutes=4, seconds=59), False),
        (timedelta(minutes=4), False),  # AC-09.2
        (timedelta(0), False),
    ],
)
def test_cancel_window(w: World, before: timedelta, ok: bool) -> None:
    post = _post(w)
    w.clock.set(AT - before)
    if ok:
        assert cancel_post(w.db, w.clock, w.user, post.id).status is PostStatus.CANCELLED
    else:
        assert _err(cancel_post, w.db, w.clock, w.user, post.id).code == "CANCEL_WINDOW_CLOSED"
        assert post.status is PostStatus.SCHEDULED


@pytest.mark.req("BR-08")
@pytest.mark.parametrize("status", [s for s in PostStatus if s is not PostStatus.SCHEDULED])
def test_cancel_requires_scheduled(w: World, status: PostStatus) -> None:
    """AC-09.4; durum kontrolü süreden önce gelir (süre geçmiş olsa da POST_STATE_INVALID)."""
    post = _post(w, status)
    w.clock.set(AT + timedelta(hours=1))
    assert _err(cancel_post, w.db, w.clock, w.user, post.id).code == "POST_STATE_INVALID"
    assert post.status is status


def test_cancel_other_users_post_is_404(w: World) -> None:
    post = _post(w)
    other = w.add_user("baska@x.test")
    assert _err(cancel_post, w.db, w.clock, other, post.id).code == "NOT_FOUND"
    assert _err(cancel_post, w.db, w.clock, w.user, 9999).code == "NOT_FOUND"


# --- Yeniden zamanlama ------------------------------------------------------------


def test_reschedule_same_day(w: World) -> None:
    """AC-09.3: 10:00 → 18:00, durum SCHEDULED kalır."""
    post = _post(w)
    new = datetime(2027, 1, 11, 18, 0, tzinfo=UTC)
    moved = reschedule_post(w.db, w.clock, w.user, post.id, new)
    assert (moved.scheduled_at, moved.status) == (new, PostStatus.SCHEDULED)


def test_reschedule_converts_to_utc(w: World) -> None:
    from datetime import timezone

    post = _post(w)
    istanbul = timezone(timedelta(hours=3))
    moved = reschedule_post(
        w.db, w.clock, w.user, post.id, datetime(2027, 1, 11, 21, 0, tzinfo=istanbul)
    )
    assert moved.scheduled_at == datetime(2027, 1, 11, 18, 0, tzinfo=UTC)
    assert moved.scheduled_at.tzinfo is UTC


@pytest.mark.req("BR-06")
@pytest.mark.parametrize("minutes", [30, 59, -59])
def test_reschedule_ignores_itself(w: World, minutes: int) -> None:
    """FR-11b: BR-06 değerlendirmesinde yayının kendisi dikkate alınmaz."""
    post = _post(w)
    moved = reschedule_post(w.db, w.clock, w.user, post.id, AT + timedelta(minutes=minutes))
    assert moved.scheduled_at == AT + timedelta(minutes=minutes)


@pytest.mark.req("BR-06")
@pytest.mark.parametrize(("delta", "ok"), [(59, False), (60, True)])
def test_reschedule_conflict_with_other_post(w: World, delta: int, ok: bool) -> None:
    post = _post(w)
    other_at = datetime(2027, 1, 11, 20, 0, tzinfo=UTC)
    w.db.add(
        ScheduledPost(
            project_id=post.project_id,
            social_account_id=post.social_account_id,
            platform=Platform.YOUTUBE_SHORTS,
            account_handle="@x",
            scheduled_at=other_at,
            caption_text="x",
            status=PostStatus.SCHEDULED,
            created_at=AT,
        )
    )
    w.db.flush()
    new = other_at - timedelta(minutes=delta)
    if ok:
        assert reschedule_post(w.db, w.clock, w.user, post.id, new).scheduled_at == new
    else:
        err = _err(reschedule_post, w.db, w.clock, w.user, post.id, new)
        assert err.code == "SCHEDULE_CONFLICT"
        assert post.scheduled_at == AT


@pytest.mark.req("BR-05")
@pytest.mark.parametrize(
    ("minutes", "ok"), [(14, False), (15, True), (43_200, True), (43_201, False)]
)
def test_reschedule_window(w: World, minutes: int, ok: bool) -> None:
    post = _post(w)
    new = w.clock.now() + timedelta(minutes=minutes)
    if ok:
        assert reschedule_post(w.db, w.clock, w.user, post.id, new).scheduled_at == new
    else:
        err = _err(reschedule_post, w.db, w.clock, w.user, post.id, new)
        assert err.code == "SCHEDULE_OUT_OF_WINDOW"


@pytest.mark.req("BR-08")
@pytest.mark.parametrize(
    ("before", "code"),
    [(timedelta(minutes=5), None), (timedelta(minutes=4), "CANCEL_WINDOW_CLOSED")],
)
def test_reschedule_window_uses_current_time(w: World, before: timedelta, code: str | None) -> None:
    """BR-08 mevcut planlanan zamana göre; ardından yeni zaman BR-05'e uymalı."""
    post = _post(w, at=datetime(2027, 1, 10, 12, 0, tzinfo=UTC))
    w.clock.set(post.scheduled_at - before)
    new = datetime(2027, 1, 11, 12, 0, tzinfo=UTC)
    if code is None:
        assert reschedule_post(w.db, w.clock, w.user, post.id, new).scheduled_at == new
    else:
        assert _err(reschedule_post, w.db, w.clock, w.user, post.id, new).code == code


@pytest.mark.parametrize(
    "status", [PostStatus.PENDING_APPROVAL, PostStatus.PUBLISHED, PostStatus.CANCELLED]
)
def test_reschedule_requires_scheduled(w: World, status: PostStatus) -> None:
    post = _post(w, status)
    err = _err(reschedule_post, w.db, w.clock, w.user, post.id, AT + timedelta(hours=2))
    assert err.code == "POST_STATE_INVALID"


def test_reschedule_rejects_seconds(w: World) -> None:
    post = _post(w)
    err = _err(reschedule_post, w.db, w.clock, w.user, post.id, AT + timedelta(hours=2, seconds=5))
    assert (err.code, err.fields) == ("VALIDATION_ERROR", {"scheduled_at": "VALIDATION_ERROR"})


def test_reschedule_other_users_post_is_404(w: World) -> None:
    post = _post(w)
    other = w.add_user("baska@x.test")
    err = _err(reschedule_post, w.db, w.clock, other, post.id, AT + timedelta(hours=2))
    assert err.code == "NOT_FOUND"


@pytest.mark.req("FR-04")
def test_reschedule_without_account_is_not_available(w: World) -> None:
    """K-36/K-39: hesabı kaldırılmış (bağlantısı boş) yayın taşınamaz."""
    post = _post(w)
    post.social_account_id = None
    w.db.flush()
    err = _err(reschedule_post, w.db, w.clock, w.user, post.id, AT + timedelta(hours=2))
    assert err.code == "ACCOUNT_NOT_AVAILABLE"
