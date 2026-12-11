"""T9.5 — geriye dönük bağlantılar: FR-07d (aktif yayınlı projede düzenleme) ve FR-04d
(hesap kaldırılınca PUBLISHING dışındaki aktif yayınlar CANCELLED + bildirim)."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import NotificationType, PostStatus, ProjectStatus
from app.errors import AppError
from app.models.brand_profile import BrandProfile
from app.models.notification import Notification
from app.models.post import ScheduledPost
from app.rules.post_states import ACTIVE_STATUSES
from app.services import post_links  # noqa: F401 — kancayı kaydeder
from app.services.scripts import edit_script
from app.services.social_accounts import remove_account
from tests.unit.test_post_scheduling import World

AT = datetime(2027, 1, 11, 10, 0, tzinfo=UTC)
SCENES = [
    {
        "narration": "Taze çekirdekler her sabah öğütülür.",
        "visual_description": "Kahve öğütücü yakın plan",
    }
] * 3


def _profile(w: World) -> BrandProfile:
    return BrandProfile(
        user_id=w.user.id,
        business_name="Moda Kahve",
        sector="FOOD_BEVERAGE",
        audience="Kadıköy",
        tone="FRIENDLY",
        cta=None,
        banned_words=[],
        created_at=AT,
        updated_at=AT,
    )


@pytest.fixture
def w(db: Session) -> World:
    return World(db)


# --- FR-07d -------------------------------------------------------------------


@pytest.mark.req("FR-07")
@pytest.mark.parametrize("status", list(PostStatus))
def test_edit_blocked_by_active_post(w: World, status: PostStatus) -> None:
    """AC-05.4: aktif yayın (onay bekliyor, planlandı, yeniden deneme, yayınlanıyor) varsa ret."""
    post = w.post_at(w.account(), AT, status)
    project = w.db.get(type(w.project()), post.project_id)
    assert project is not None and project.status is ProjectStatus.RENDERED
    if status in ACTIVE_STATUSES:
        with pytest.raises(AppError) as err:
            edit_script(w.db, w.clock, project, _profile(w), "Yeni başlık", SCENES)
        assert err.value.code == "PROJECT_HAS_ACTIVE_POSTS"
        assert (project.status, project.video_path) == (ProjectStatus.RENDERED, "videos/x.mp4")
    else:
        edit_script(w.db, w.clock, project, _profile(w), "Yeni başlık", SCENES)
        assert project.status is ProjectStatus.SCRIPT_READY


@pytest.mark.req("FR-07")
def test_state_check_comes_before_active_posts(w: World) -> None:
    project = w.project(status=ProjectStatus.RENDERING)
    with pytest.raises(AppError) as err:
        edit_script(w.db, w.clock, project, _profile(w), "Başlık", SCENES)
    assert err.value.code == "PROJECT_STATE_INVALID"


@pytest.mark.req("FR-07")
def test_active_posts_checked_before_validation(w: World) -> None:
    post = w.post_at(w.account(), AT, PostStatus.SCHEDULED)
    project = w.db.get(type(w.project()), post.project_id)
    with pytest.raises(AppError) as err:
        edit_script(w.db, w.clock, project, _profile(w), "", [])
    assert err.value.code == "PROJECT_HAS_ACTIVE_POSTS"


# --- FR-04d -------------------------------------------------------------------


@pytest.mark.req("FR-04")
def test_removal_cancels_active_posts_except_publishing(w: World) -> None:
    account, other_account = w.account(), w.account(handle="diger")
    posts = {s: w.post_at(account, AT, s) for s in PostStatus}
    untouched = w.post_at(other_account, AT, PostStatus.SCHEDULED)
    remove_account(w.db, w.clock, account)
    w.db.expire_all()
    cancelled = {PostStatus.PENDING_APPROVAL, PostStatus.SCHEDULED, PostStatus.RETRY_WAIT}
    for original, post in posts.items():
        expected = PostStatus.CANCELLED if original in cancelled else original
        assert post.status is expected, original
        assert post.social_account_id is None  # ON DELETE SET NULL (K-36)
        assert (post.platform, post.account_handle) == (account.platform, "@modakahve")
    assert untouched.status is PostStatus.SCHEDULED
    notes = w.db.scalars(select(Notification).order_by(Notification.related_id)).all()
    assert [(n.type, n.related_id, n.user_id) for n in notes] == [
        (NotificationType.POST_CANCELLED_BY_SYSTEM, posts[s].id, w.user.id)
        for s in PostStatus
        if s in cancelled
    ]


@pytest.mark.req("FR-04")
def test_removal_without_posts_creates_no_notification(w: World) -> None:
    remove_account(w.db, w.clock, w.account())
    assert w.db.scalars(select(Notification)).all() == []
    assert w.db.scalars(select(ScheduledPost)).all() == []
