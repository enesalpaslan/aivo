"""Onay ve ret (FR-19a, b; BR-17; T13.1)."""

from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.enums import ApprovalMode, PostStatus, TopicStatus
from app.errors import AppError
from app.services.posts import APPROVAL_LEAD, approve_post, reject_post
from tests.unit.test_series_runs import SLOT
from tests.unit.test_topic_lifecycle import TOPIC, Life

pytestmark = pytest.mark.req("FR-19", "BR-17")


@pytest.fixture
def life(db: Session, tmp_path: Path) -> Life:
    return Life(db, tmp_path)


def test_lead_is_60_minutes() -> None:
    assert timedelta(minutes=60) == APPROVAL_LEAD


def test_approve_schedules_and_keeps_topic(life: Life) -> None:
    post = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    assert approve_post(life.db, life.clock, life.user, post.id) is post
    assert post.status is PostStatus.SCHEDULED
    assert life.topic_row().status is TopicStatus.IN_PROGRESS


def test_reject_removes_topic(life: Life) -> None:
    post = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    reject_post(life.db, life.clock, life.user, post.id)
    assert post.status is PostStatus.REJECTED
    assert life.topic_row().status is TopicStatus.REMOVED
    assert TOPIC not in life.queue()


@pytest.mark.parametrize("action", [approve_post, reject_post])
@pytest.mark.parametrize(
    ("offset", "ok"),
    [
        (timedelta(minutes=-60, seconds=-1), True),
        (timedelta(minutes=-60), True),  # sınır anı kabul
        (timedelta(minutes=-60, microseconds=1), False),
        (timedelta(minutes=-59), False),
    ],
)
def test_window_boundary(life: Life, action: object, offset: timedelta, ok: bool) -> None:
    post = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    life.clock.set(SLOT + offset)
    if ok:
        action(life.db, life.clock, life.user, post.id)  # type: ignore[operator]
        assert post.status is not PostStatus.PENDING_APPROVAL
    else:
        with pytest.raises(AppError) as err:
            action(life.db, life.clock, life.user, post.id)  # type: ignore[operator]
        assert err.value.code == "APPROVAL_WINDOW_CLOSED"
        assert post.status is PostStatus.PENDING_APPROVAL


@pytest.mark.parametrize("action", [approve_post, reject_post])
@pytest.mark.parametrize(
    ("status", "late", "code"),
    [
        (PostStatus.EXPIRED, False, "APPROVAL_WINDOW_CLOSED"),  # süre içinde bile EXPIRED önce
        (PostStatus.EXPIRED, True, "APPROVAL_WINDOW_CLOSED"),
        (PostStatus.SCHEDULED, False, "POST_STATE_INVALID"),
        (PostStatus.SCHEDULED, True, "APPROVAL_WINDOW_CLOSED"),  # süre kontrolü önce
        (PostStatus.REJECTED, False, "POST_STATE_INVALID"),
        (PostStatus.CANCELLED, False, "POST_STATE_INVALID"),
    ],
)
def test_check_order(life: Life, action: object, status: PostStatus, late: bool, code: str) -> None:
    post = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    post.status = status
    if late:
        life.clock.set(SLOT - timedelta(minutes=30))
    with pytest.raises(AppError) as err:
        action(life.db, life.clock, life.user, post.id)  # type: ignore[operator]
    assert err.value.code == code
    assert post.status is status


@pytest.mark.req("NFR-04")
def test_other_users_post_is_404(life: Life) -> None:
    post = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    stranger = life.add_user("baska@isletme.test")
    with pytest.raises(AppError) as err:
        approve_post(life.db, life.clock, stranger, post.id)
    assert err.value.code == "NOT_FOUND"


def test_post_out_seconds_left_never_negative(life: Life) -> None:
    from app.routers.posts import post_out

    post = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    assert post_out(post).approval_seconds_left is None
    assert post_out(post, SLOT).approval_seconds_left == 0
    assert post_out(post, SLOT - timedelta(minutes=61)).approval_seconds_left == 60
