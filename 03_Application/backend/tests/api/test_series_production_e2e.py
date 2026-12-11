"""Uçtan uca (test modu): ACTIVE seri → saat üretim zamanına → tick çalıştırma açar →
üretim işi + gerçek render (FFmpeg) + açıklama → slot için PENDING_APPROVAL yayın (FR-18)."""

# ruff: noqa: F811
from datetime import datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.clock import to_istanbul
from app.enums import (
    ApprovalMode,
    Language,
    Platform,
    PostStatus,
    ProjectStatus,
    SeriesRunStatus,
    SeriesStatus,
    TopicStatus,
    VisualStyle,
    Voice,
)
from app.models.brand_profile import BrandProfile
from app.models.post import ScheduledPost
from app.models.project import VideoProject
from app.models.series import Series, SeriesRun, SeriesTopic
from app.models.social_account import SocialAccount
from tests.api.test_test_mode import _admin, tm_client  # noqa: F401
from tests.factories import add_user, auth_header

pytestmark = pytest.mark.req("FR-18")


def seed_active_series(app: Any, uid: int, now: datetime, time: str) -> int:
    """Marka profili + Instagram hesabı + her gün `time`'da ACTIVE seri + 1 konu."""
    with app.state.session_factory() as s:  # type: ignore[attr-defined]
        s.add(
            BrandProfile(
                user_id=uid,
                business_name="Moda Kahve",
                sector="FOOD_BEVERAGE",
                audience="Kadıköy kahve severler",
                tone="FRIENDLY",
                cta=None,
                banned_words=[],
                created_at=now,
                updated_at=now,
            )
        )
        account = SocialAccount(
            user_id=uid,
            platform=Platform.INSTAGRAM_REELS,
            platform_account_id="ig-1",
            handle="@modakahve",
            token_encrypted="v1:x",
            token_expires_at=now + timedelta(days=60),
            created_at=now,
        )
        s.add(account)
        s.flush()
        series = Series(
            user_id=uid,
            name="Demleme ipuçları",
            pillar="Kahve demleme ipuçları",
            social_account_id=account.id,
            days=["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"],
            time=time,
            language=Language.TR,
            voice=Voice.TR_FEMALE,
            visual_style=VisualStyle.MINIMAL,
            target_duration=15,
            approval_mode=ApprovalMode.MANUAL_APPROVAL,
            status=SeriesStatus.ACTIVE,
            activated_at=now,
            created_at=now,
            updated_at=now,
        )
        s.add(series)
        s.flush()
        s.add(
            SeriesTopic(
                series_id=series.id,
                text="V60 ile filtre kahve demleme",
                position=0,
                status=TopicStatus.QUEUED,
                created_at=now,
            )
        )
        s.commit()
        return series.id


def test_active_series_produces_video_and_pending_post(tm_client: TestClient) -> None:
    app = tm_client.app
    h = _admin(tm_client)
    uid = add_user(tm_client, "elif@kahveci.test")
    now = app.state.clock.now()  # type: ignore[attr-defined]
    slot_local = to_istanbul(now + timedelta(hours=2)).replace(second=0, microsecond=0)
    series_id = seed_active_series(app, uid, now, slot_local.strftime("%H:%M"))

    # Bugünkü slotun (now+2 sa) üretim zamanı aktifleştirmeden önce → atlanır; yarınki
    # slotun üretim zamanı now+2 sa (BR-16).
    tm_client.post("/api/test/clock/advance", json={"minutes": 119}, headers=h)
    with app.state.session_factory() as s:  # type: ignore[attr-defined]
        assert s.scalars(select(SeriesRun)).all() == []
    h = auth_header(tm_client, "admin@aivo.test")  # oturum 1 sa sonra doldu (app saati)
    resp = tm_client.post("/api/test/clock/advance", json={"minutes": 1}, headers=h)
    assert resp.status_code == 200
    assert app.state.jobs.drain() >= 2  # type: ignore[attr-defined]  # üretim + render

    with app.state.session_factory() as s:  # type: ignore[attr-defined]
        run = s.scalars(select(SeriesRun).where(SeriesRun.series_id == series_id)).one()
        assert (run.status, run.reason) == (SeriesRunStatus.COMPLETED, None)
        assert run.slot_at == slot_local + timedelta(days=1)
        project = s.get_one(VideoProject, run.project_id)
        assert project.status is ProjectStatus.RENDERED
        assert project.video_path
        post = s.get_one(ScheduledPost, run.post_id)
        assert (post.status, post.scheduled_at) == (PostStatus.PENDING_APPROVAL, run.slot_at)
        topic = s.scalars(select(SeriesTopic)).one()
        assert topic.status is TopicStatus.IN_PROGRESS
