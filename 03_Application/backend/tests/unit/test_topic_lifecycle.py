"""Seri konusunun yaşam döngüsü — yayın durum olayları (SRS 5.6; T12.4)."""

from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import ApprovalMode, PostStatus, ProjectStatus, TopicStatus
from app.models.post import ScheduledPost
from app.models.series import SeriesTopic
from app.rules.post_states import PostEvent
from app.services import post_events
from app.services.post_events import apply_post_event, set_post_status
from app.services.posts import cancel_post, reschedule_post
from app.services.social_accounts import remove_account
from tests.unit.test_series_production import Prod
from tests.unit.test_series_runs import SLOT

pytestmark = pytest.mark.req("FR-19")

TOPIC = "V60 ile filtre kahve"


class Life(Prod):
    def series_post(self, mode: ApprovalMode = ApprovalMode.AUTO_PUBLISH) -> ScheduledPost:
        self.series.approval_mode = mode
        self.start()
        self.rendered()
        post = self.post()
        assert post is not None
        return post

    def topic_row(self) -> SeriesTopic:
        return self.db.scalars(select(SeriesTopic).where(SeriesTopic.text == TOPIC)).one()

    def queue(self) -> list[str]:
        rows = self.db.scalars(
            select(SeriesTopic)
            .where(SeriesTopic.status == TopicStatus.QUEUED)
            .order_by(SeriesTopic.position)
        ).all()
        return [t.text for t in rows]

    def publishing(self, post: ScheduledPost) -> None:
        self.clock.set(SLOT)
        apply_post_event(self.db, post, PostEvent.PUBLISH_STARTED, self.clock.now())


@pytest.fixture
def life(db: Session, tmp_path: Path) -> Life:
    return Life(db, tmp_path)


def test_published_post_publishes_topic_with_time(life: Life) -> None:
    post = life.series_post()
    life.publishing(post)
    assert life.topic_row().status is TopicStatus.IN_PROGRESS
    life.clock.advance(timedelta(seconds=40))
    apply_post_event(life.db, post, PostEvent.UPLOAD_SUCCEEDED, life.clock.now())
    topic = life.topic_row()
    assert (topic.status, topic.published_at) == (TopicStatus.PUBLISHED, life.clock.now())
    assert TOPIC not in life.queue()


def test_failed_post_requeues_topic_at_front(life: Life) -> None:
    post = life.series_post()
    life.publishing(post)
    apply_post_event(life.db, post, PostEvent.PUBLISH_FAILED, life.clock.now())
    assert life.queue()[0] == TOPIC
    assert life.topic_row().published_at is None


def test_retry_wait_keeps_topic_in_progress(life: Life) -> None:
    post = life.series_post()
    life.publishing(post)
    apply_post_event(life.db, post, PostEvent.TRANSIENT_FAILURE, life.clock.now())
    assert life.topic_row().status is TopicStatus.IN_PROGRESS


def test_user_cancel_requeues_topic(life: Life) -> None:
    post = life.series_post()
    cancel_post(life.db, life.clock, life.user, post.id)
    assert post.status is PostStatus.CANCELLED
    assert life.queue()[0] == TOPIC


@pytest.mark.req("FR-11")
def test_reschedule_keeps_topic(life: Life) -> None:
    post = life.series_post()
    reschedule_post(life.db, life.clock, life.user, post.id, SLOT + timedelta(hours=3))
    assert life.topic_row().status is TopicStatus.IN_PROGRESS


@pytest.mark.req("FR-04")
def test_account_removal_cancel_requeues_topic(life: Life) -> None:
    post = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    remove_account(life.db, life.clock, life.ig)
    assert post.status is PostStatus.CANCELLED
    assert life.queue()[0] == TOPIC


@pytest.mark.parametrize(
    ("status", "expected"),
    [(PostStatus.EXPIRED, TopicStatus.QUEUED), (PostStatus.REJECTED, TopicStatus.REMOVED)],
)
def test_expired_and_rejected(life: Life, status: PostStatus, expected: TopicStatus) -> None:
    """Olayları T13.1/T13.2 üretir; bağlantı burada hazırdır (BR-17)."""
    post = life.series_post(ApprovalMode.MANUAL_APPROVAL)
    set_post_status(life.db, post, status, life.clock.now())
    assert life.topic_row().status is expected
    assert (TOPIC in life.queue()) is (expected is TopicStatus.QUEUED)


def test_topic_no_longer_in_progress_is_untouched(life: Life) -> None:
    post = life.series_post()
    life.topic_row().status = TopicStatus.REMOVED
    cancel_post(life.db, life.clock, life.user, post.id)
    assert life.topic_row().status is TopicStatus.REMOVED


def test_manual_post_without_series_is_ignored(life: Life) -> None:
    project = life.project(status=ProjectStatus.RENDERED)
    post = life.post_at(life.ig, SLOT, PostStatus.SCHEDULED)
    post.project_id = project.id
    life.db.flush()
    cancel_post(life.db, life.clock, life.user, post.id)
    assert life.statuses()[0] == (TOPIC, TopicStatus.QUEUED)


def test_hooks_run_only_on_real_change(life: Life, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[PostStatus, PostStatus]] = []
    monkeypatch.setattr(
        post_events, "STATUS_HOOKS", [lambda s, p, old, now: calls.append((old, p.status))]
    )
    post = life.post_at(life.ig, SLOT, PostStatus.SCHEDULED)
    set_post_status(life.db, post, PostStatus.SCHEDULED, life.clock.now())
    assert calls == []
    status = apply_post_event(life.db, post, PostEvent.USER_CANCEL, life.clock.now())
    assert status is PostStatus.CANCELLED
    assert calls == [(PostStatus.SCHEDULED, PostStatus.CANCELLED)]
