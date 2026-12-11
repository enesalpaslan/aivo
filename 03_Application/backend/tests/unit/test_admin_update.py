"""Askıya alma, yeniden aktifleştirme, plan (FR-14b–d; BR-14; T15.2)."""

from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy.orm import Session

from app.enums import (
    ApprovalMode,
    NotificationType,
    PauseReason,
    Plan,
    PostStatus,
    Role,
    SeriesRunStatus,
    SeriesStatus,
    TopicStatus,
    UserStatus,
)
from app.errors import AppError
from app.services.admin_users import update_user
from tests.unit.test_series_runs import SLOT
from tests.unit.test_topic_lifecycle import TOPIC, Life

pytestmark = pytest.mark.req("FR-14")


class Admin(Life):
    def __init__(self, db: Session, tmp_path: Path) -> None:
        super().__init__(db, tmp_path)
        self.admin = self.add_user("admin@aivo.test")
        self.admin.role = Role.ADMIN
        db.flush()

    def update(self, **body: Any) -> Any:
        return update_user(self.db, self.clock, self.admin, self.user.id, body)

    def error(self, user_id: int | None = None, **body: Any) -> str:
        with pytest.raises(AppError) as err:
            update_user(self.db, self.clock, self.admin, user_id or self.user.id, body)
        return err.value.code


@pytest.fixture
def a(db: Session, tmp_path: Path) -> Admin:
    return Admin(db, tmp_path)


# --- askıya alma (FR-14b) ---


def test_suspend_cancels_active_posts_and_pauses_series(a: Admin) -> None:
    pending = a.series_post(ApprovalMode.MANUAL_APPROVAL)
    scheduled = a.post_at(a.ig, SLOT + timedelta(hours=5), PostStatus.SCHEDULED)
    retry = a.post_at(a.ig, SLOT + timedelta(hours=7), PostStatus.RETRY_WAIT)
    publishing = a.post_at(a.ig, SLOT + timedelta(hours=9), PostStatus.PUBLISHING)
    published = a.post_at(a.ig, SLOT - timedelta(hours=9), PostStatus.PUBLISHED)
    paused = a.add_series(a.ig)
    paused.status = SeriesStatus.PAUSED
    user = a.update(status="SUSPENDED")
    assert user.status is UserStatus.SUSPENDED
    for post in (pending, scheduled, retry):
        assert post.status is PostStatus.CANCELLED
    assert publishing.status is PostStatus.PUBLISHING  # süren deneme biter (K-41)
    assert published.status is PostStatus.PUBLISHED
    assert (a.series.status, a.series.pause_reason) == (
        SeriesStatus.PAUSED,
        PauseReason.ACCOUNT_SUSPENDED,
    )
    assert paused.pause_reason is None  # zaten duraklatılmış olana dokunulmaz
    assert (NotificationType.SERIES_PAUSED_BY_SYSTEM, a.series.id) in a.notes()
    assert (NotificationType.POST_CANCELLED_BY_SYSTEM, pending.id) in a.notes()
    assert a.queue()[0] == TOPIC  # iptal edilen seri yayınının konusu başa (SRS 5.6)


def test_reactivate_does_not_restore(a: Admin) -> None:
    post = a.series_post(ApprovalMode.MANUAL_APPROVAL)
    a.update(status="SUSPENDED")
    user = a.update(status="ACTIVE")
    assert user.status is UserStatus.ACTIVE
    assert post.status is PostStatus.CANCELLED
    assert a.series.status is SeriesStatus.PAUSED


def test_same_status_is_noop(a: Admin) -> None:
    post = a.series_post(ApprovalMode.MANUAL_APPROVAL)
    a.update(status="ACTIVE")
    assert post.status is PostStatus.PENDING_APPROVAL
    a.update(status="SUSPENDED")
    before = len(a.notes())
    a.update(status="SUSPENDED")
    assert len(a.notes()) == before


@pytest.mark.req("FR-18")
def test_running_production_is_skipped_after_suspension(a: Admin) -> None:
    run = a.start()  # 1. adım bitti, render sürüyor
    a.update(status="SUSPENDED")
    a.rendered()
    assert (run.status, run.reason) == (SeriesRunStatus.SKIPPED, "ACCOUNT_SUSPENDED")
    assert a.post() is None
    assert a.topic_row().status is TopicStatus.QUEUED


def test_cannot_suspend_self(a: Admin) -> None:
    assert a.error(a.admin.id, status="SUSPENDED") == "CANNOT_SUSPEND_SELF"
    assert a.admin.status is UserStatus.ACTIVE


def test_admin_may_change_own_plan_field_without_suspending(a: Admin) -> None:
    user = update_user(a.db, a.clock, a.admin, a.admin.id, {"status": "ACTIVE"})
    assert user.status is UserStatus.ACTIVE


# --- plan (FR-14d; BR-14) ---


def test_upgrade_keeps_series(a: Admin) -> None:
    user = a.update(plan="PRO")
    assert user.plan is Plan.PRO
    assert a.series.status is SeriesStatus.ACTIVE


@pytest.mark.parametrize(("active", "paused"), [(1, False), (2, True)])
def test_downgrade_pauses_all_when_over_limit(a: Admin, active: int, paused: bool) -> None:
    a.user.plan = Plan.PRO
    extra = [a.add_series(a.ig) for _ in range(active - 1)]
    a.update(plan="FREE")
    assert a.user.plan is Plan.FREE
    expected = SeriesStatus.PAUSED if paused else SeriesStatus.ACTIVE
    assert all(s.status is expected for s in [a.series, *extra])
    if paused:
        assert {s.pause_reason for s in [a.series, *extra]} == {PauseReason.PLAN_DOWNGRADE}
        notes = [n for n in a.notes() if n[0] is NotificationType.SERIES_PAUSED_BY_SYSTEM]
        assert len(notes) == active


def test_status_and_plan_together(a: Admin) -> None:
    user = a.update(status="SUSPENDED", plan="PRO")
    assert (user.status, user.plan) == (UserStatus.SUSPENDED, Plan.PRO)


# --- doğrulama ---


@pytest.mark.parametrize(
    "body",
    [{}, {"status": "DELETED"}, {"plan": "GOLD"}, {"status": 1}, {"plan": None, "status": None}],
)
def test_validation(a: Admin, body: dict[str, Any]) -> None:
    assert a.error(**body) == "VALIDATION_ERROR"


def test_missing_user(a: Admin) -> None:
    assert a.error(9999, status="SUSPENDED") == "NOT_FOUND"
