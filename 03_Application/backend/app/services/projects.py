"""Video projesi servisi (FR-05). Ton projede tutulmaz, marka profilinden okunur."""

from collections.abc import Mapping
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import Clock
from app.config import PlatformProfile
from app.enums import Language, Platform, ProjectStatus, VisualStyle, Voice
from app.errors import AppError
from app.models.project import VideoProject
from app.models.user import User
from app.rules.project import normalize_topic, parse_platforms, validate_project_input


def create_project(
    session: Session,
    clock: Clock,
    user: User,
    data: Mapping[str, Any],
    profiles: Mapping[Platform, PlatformProfile],
) -> VideoProject:
    """Geçerli istekte DRAFT proje; geçersizde kayıt oluşturmadan VALIDATION_ERROR."""
    errors = validate_project_input(data, profiles)
    if errors:
        raise AppError("VALIDATION_ERROR", fields=errors)
    now = clock.now()
    project = VideoProject(
        user_id=user.id,
        topic=normalize_topic(data["topic"]),
        target_platforms=parse_platforms(data["target_platforms"]),
        language=Language(data["language"]),
        voice=Voice(data["voice"]),
        visual_style=VisualStyle(data["visual_style"]),
        target_duration=data["target_duration"],
        status=ProjectStatus.DRAFT,
        created_at=now,
        updated_at=now,
    )
    session.add(project)
    session.flush()
    return project


def get_project(session: Session, user: User, project_id: int) -> VideoProject:
    """Kullanıcının projesi; yoksa veya başkasınınsa 404 (NFR-04b: varlık sızmaz)."""
    project = session.scalar(
        select(VideoProject).where(VideoProject.id == project_id, VideoProject.user_id == user.id)
    )
    if project is None:
        raise AppError("NOT_FOUND")
    return project
