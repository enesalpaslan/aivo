"""Yönetici hesap listesi (FR-14a; T15.1)."""

from datetime import timedelta

import pytest
from sqlalchemy.orm import Session

from app.enums import Plan, ProjectStatus, RenderJobStatus, Role, SeriesStatus, UserStatus
from app.models.brand_profile import BrandProfile
from app.models.render_job import RenderJob
from app.services.admin_users import PAGE_SIZE, list_users
from tests.unit.test_series_runs import ACTIVATED, Env

pytestmark = pytest.mark.req("FR-14")


@pytest.fixture
def env(db: Session) -> Env:
    e = Env(db)
    db.add(
        BrandProfile(
            user_id=e.user.id,
            business_name="Moda Kahve",
            sector="FOOD_BEVERAGE",
            audience="Kahve severler",
            tone="FRIENDLY",
            cta=None,
            banned_words=[],
            created_at=ACTIVATED,
            updated_at=ACTIVATED,
        )
    )
    project = e.project(status=ProjectStatus.RENDERED)
    for started, status in [
        (ACTIVATED, RenderJobStatus.SUCCEEDED),  # bu ay, sayılır
        (ACTIVATED, RenderJobStatus.FAILED),  # başarısız sayılmaz (BR-03)
        (ACTIVATED - timedelta(days=20), RenderJobStatus.SUCCEEDED),  # geçen ay
    ]:
        db.add(RenderJob(project_id=project.id, status=status, started_at=started))
    paused = e.add_series(e.ig)
    paused.status = SeriesStatus.PAUSED
    e.user.plan = Plan.PRO
    db.flush()
    return e


def test_columns(env: Env) -> None:
    other = env.add_user("baska@isletme.test")
    other.status = UserStatus.SUSPENDED
    admin = env.add_user("admin@aivo.test")
    admin.role = Role.ADMIN
    env.db.flush()
    rows, total = list_users(env.db, env.clock, status=None, page=1)
    assert total == 3
    by_email = {r.email: r for r in rows}
    elif_ = by_email["elif@kahveci.test"]
    assert (elif_.business_name, elif_.plan, elif_.status, elif_.role) == (
        "Moda Kahve",
        Plan.PRO,
        UserStatus.ACTIVE,
        Role.BUSINESS,
    )
    assert (elif_.quota_used, elif_.quota_limit, elif_.active_series) == (1, 100, 1)
    assert (
        by_email["baska@isletme.test"].business_name,
        by_email["baska@isletme.test"].active_series,
    ) == (None, 0)
    assert by_email["admin@aivo.test"].role is Role.ADMIN


@pytest.mark.parametrize(
    ("status", "emails"),
    [
        (UserStatus.ACTIVE, ["elif@kahveci.test"]),
        (UserStatus.SUSPENDED, ["baska@isletme.test"]),
    ],
)
def test_status_filter(env: Env, status: UserStatus, emails: list[str]) -> None:
    env.add_user("baska@isletme.test").status = UserStatus.SUSPENDED
    env.db.flush()
    rows, total = list_users(env.db, env.clock, status=status, page=1)
    assert ([r.email for r in rows], total) == (emails, len(emails))


def test_order_and_pagination(env: Env) -> None:
    for i in range(PAGE_SIZE):
        u = env.add_user(f"isletme{i:02d}@test.test")
        u.created_at = ACTIVATED + timedelta(minutes=i)
    env.db.flush()
    rows, total = list_users(env.db, env.clock, status=None, page=1)
    assert (len(rows), total) == (PAGE_SIZE, PAGE_SIZE + 1)
    assert rows[0].email == f"isletme{PAGE_SIZE - 1:02d}@test.test"  # en yeni önce
    rest, _ = list_users(env.db, env.clock, status=None, page=2)
    assert [r.email for r in rest] == ["elif@kahveci.test"]
