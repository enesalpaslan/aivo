"""Onay süresi dolumu (FR-19c; BR-17; SRS 5.6; T13.2)."""

from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.orm import Session

from app.enums import ApprovalMode, NotificationType, PostStatus, TopicStatus
from app.jobs.scheduler import TICK_INTERVAL_SECONDS
from app.services.approval_expiry import (
    TICK_TASK_NAME,
    expire_pending_posts,
    register_approval_expiry,
)
from tests.unit.test_series_runs import SLOT
from tests.unit.test_topic_lifecycle import TOPIC, Life

pytestmark = pytest.mark.req("FR-19", "BR-17")
DEADLINE = SLOT - timedelta(minutes=60)


@pytest.fixture
def life(db: Session, tmp_path: Path) -> Life:
    return Life(db, tmp_path)


def test_tick_runs_at_least_every_60_seconds() -> None:
    assert TICK_INTERVAL_SECONDS <= 60


@pytest.mark.parametrize(
    ("now", "expired"),
    [
        (DEADLINE - timedelta(seconds=1), False),
        (DEADLINE, False),  # sınır anı: onay hâlâ mümkün
        (DEADLINE + timedelta(microseconds=1), True),
        (SLOT + timedelta(hours=1), True),
    ],
)
def test_boundary(life: Life, now: Any, expired: bool) -> None:
    post = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    life.clock.set(now)
    ids = expire_pending_posts(life.db, life.clock, now)
    assert (ids == [post.id]) is expired
    assert post.status is (PostStatus.EXPIRED if expired else PostStatus.PENDING_APPROVAL)


def test_expiry_notifies_and_requeues_topic_at_front(life: Life) -> None:
    post = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    now = DEADLINE + timedelta(seconds=30)
    life.clock.set(now)
    expire_pending_posts(life.db, life.clock, now)
    assert (NotificationType.POST_EXPIRED, post.id) in life.notes()
    assert life.queue()[0] == TOPIC
    assert life.topic_row().status is TopicStatus.QUEUED
    assert expire_pending_posts(life.db, life.clock, now) == []  # tekrar işlenmez


def test_only_pending_approval(life: Life) -> None:
    post = life.series_post(ApprovalMode.AUTO_PUBLISH)  # SCHEDULED
    now = DEADLINE + timedelta(minutes=1)
    life.clock.set(now)
    assert expire_pending_posts(life.db, life.clock, now) == []
    assert post.status is PostStatus.SCHEDULED


def test_several_expire_newest_first_keeps_queue_order(life: Life) -> None:
    first = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    later = life.post_at(life.ig, SLOT + timedelta(hours=2), PostStatus.PENDING_APPROVAL)
    later.project_id = first.project_id
    now = SLOT + timedelta(hours=3)
    life.clock.set(now)
    assert expire_pending_posts(life.db, life.clock, now) == [later.id, first.id]


def test_register(life: Life) -> None:
    class FakeJobs:
        def __init__(self) -> None:
            self.tasks: dict[str, Any] = {}

        def add_tick_task(self, name: str, task: Any) -> None:
            self.tasks[name] = task

    jobs = FakeJobs()
    register_approval_expiry(jobs, life.clock)  # type: ignore[arg-type]
    post = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    now = SLOT
    life.clock.set(now)
    jobs.tasks[TICK_TASK_NAME](life.db, now)
    assert post.status is PostStatus.EXPIRED
