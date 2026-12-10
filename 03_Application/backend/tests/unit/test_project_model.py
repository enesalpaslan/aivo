"""T5.1 — VideoProject ve Scene modelleri (SRS 6.4)."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.enums import Language, Platform, ProjectStatus, Role, VisualStyle, Voice
from app.models import Scene, User, VideoProject

T0 = datetime(2026, 12, 10, 9, 0, tzinfo=UTC)


@pytest.fixture
def user(db: Session) -> User:
    u = User(email="elif@kahveci.test", password_hash="-", role=Role.BUSINESS, created_at=T0)
    db.add(u)
    db.commit()
    return u


def _project(user: User, **kw: object) -> VideoProject:
    values: dict[str, object] = {
        "user_id": user.id,
        "topic": "Kış için sıcak çikolata tarifimiz",
        "target_platforms": [Platform.YOUTUBE_SHORTS, Platform.TIKTOK],
        "language": Language.TR,
        "voice": Voice.TR_FEMALE,
        "visual_style": VisualStyle.MINIMAL,
        "target_duration": 60,
        "status": ProjectStatus.DRAFT,
        "created_at": T0,
        "updated_at": T0,
    }
    values.update(kw)
    return VideoProject(**values)


@pytest.mark.req("NFR-06", "FR-05")
def test_project_round_trip(db: Session, user: User) -> None:
    db.add(_project(user))
    db.commit()
    db.expire_all()
    p = db.scalars(select(VideoProject)).one()
    assert p.status is ProjectStatus.DRAFT
    assert p.target_platforms == ["YOUTUBE_SHORTS", "TIKTOK"]
    assert (p.language, p.voice, p.visual_style) == (
        Language.TR,
        Voice.TR_FEMALE,
        VisualStyle.MINIMAL,
    )
    assert p.created_at == T0
    assert p.script_title is None
    assert p.video_path is None
    assert p.scenes == []


@pytest.mark.req("NFR-06", "FR-06")
def test_scenes_ordered_by_position(db: Session, user: User) -> None:
    p = _project(user)
    p.scenes = [
        Scene(position=2, narration="iki", visual_description="b"),
        Scene(position=1, narration="bir", visual_description="a"),
    ]
    db.add(p)
    db.commit()
    db.expire_all()
    assert [s.narration for s in db.get_one(VideoProject, p.id).scenes] == ["bir", "iki"]


@pytest.mark.req("NFR-06")
def test_scene_position_unique_per_project(db: Session, user: User) -> None:
    p = _project(user)
    p.scenes = [
        Scene(position=1, narration="a", visual_description="a"),
        Scene(position=1, narration="b", visual_description="b"),
    ]
    db.add(p)
    with pytest.raises(IntegrityError):
        db.commit()


@pytest.mark.req("NFR-06")
def test_removing_scene_from_list_deletes_it(db: Session, user: User) -> None:
    p = _project(user)
    p.scenes = [Scene(position=1, narration="a", visual_description="a")]
    db.add(p)
    db.commit()
    p.scenes.clear()
    db.commit()
    assert db.scalars(select(Scene)).all() == []


@pytest.mark.req("NFR-06")
def test_deleting_user_deletes_projects_and_scenes(db: Session, user: User) -> None:
    p = _project(user)
    p.scenes = [Scene(position=1, narration="a", visual_description="a")]
    db.add(p)
    db.commit()
    db.delete(user)
    db.commit()
    assert db.scalars(select(VideoProject)).all() == []
    assert db.scalars(select(Scene)).all() == []
