"""T24.1 — TrendReport, TrendVideo, TrendIdea modelleri (SRS v2.0 6.4)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.enums import Role, TrendStatus
from app.models import TrendIdea, TrendReport, TrendVideo, User

T0 = datetime(2026, 12, 22, 9, 0, tzinfo=UTC)


@pytest.mark.req("FR-23")
def test_report_with_videos_and_ideas_round_trip_and_cascade(db: Session) -> None:
    user = User(email="elif@kahveci.test", password_hash="-", role=Role.BUSINESS, created_at=T0)
    db.add(user)
    db.flush()
    report = TrendReport(user_id=user.id, status=TrendStatus.QUEUED, started_at=T0)
    db.add(report)
    db.flush()
    vid = TrendVideo(
        report_id=report.id,
        platform_video_id="abc123",
        title="Kahve demleme sırrı",
        channel="Barista Ali",
        duration=45,
        views=5000,
        published_at=T0 - timedelta(days=3),
        thumbnail_url="https://i.ytimg.com/vi/abc123/hqdefault.jpg",
        url="https://www.youtube.com/shorts/abc123",
        analysis={"topic": "Filtre kahve"},
    )
    db.add(vid)
    db.flush()
    db.add(
        TrendIdea(
            report_id=report.id,
            title="3 adımda filtre kahve",
            hook="Kahven neden acı?",
            outline=["Öğüt", "Isıt", "Demle"],
            source_video_ids=[vid.id],
        )
    )
    db.commit()
    db.expire_all()
    loaded = db.scalars(select(TrendReport)).one()
    assert (loaded.status, loaded.step, loaded.reason, loaded.queries) == (
        TrendStatus.QUEUED,
        None,
        None,
        [],
    )
    assert loaded.finished_at is None
    (idea,) = db.scalars(select(TrendIdea)).all()
    assert (idea.outline, idea.source_video_ids, idea.use_count) == (
        ["Öğüt", "Isıt", "Demle"],
        [vid.id],
        0,
    )
    db.delete(loaded)
    db.commit()
    assert db.scalars(select(TrendVideo)).all() == []
    assert db.scalars(select(TrendIdea)).all() == []
