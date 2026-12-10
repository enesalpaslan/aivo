"""Video projesi servisi (FR-05). Ton projede tutulmaz, marka profilinden okunur."""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.clock import ISTANBUL, Clock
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


PAGE_SIZE = 20  # FR-13a


@dataclass(frozen=True)
class ProjectFilter:
    status: ProjectStatus | None = None
    platform: Platform | None = None
    created_from: date | None = None  # Europe/Istanbul takvim günü, dâhil (K-29)
    created_to: date | None = None


@dataclass(frozen=True)
class ProjectPage:
    items: list[VideoProject]
    page: int
    page_size: int
    total: int


def _local_day_start(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=ISTANBUL)


def list_projects(session: Session, user: User, flt: ProjectFilter, page: int) -> ProjectPage:
    """FR-13a: filtreli, en yeniden eskiye, sayfa başına 20."""
    if flt.created_from and flt.created_to and flt.created_from > flt.created_to:
        raise AppError("VALIDATION_ERROR", fields={"created_to": "VALIDATION_ERROR"})
    conditions = [VideoProject.user_id == user.id]
    if flt.status is not None:
        conditions.append(VideoProject.status == flt.status)
    if flt.platform is not None:
        # SQLite json_each: hedef platform listesinde değer var mı
        targets = func.json_each(VideoProject.target_platforms).table_valued("value")
        conditions.append(
            select(targets.c.value).where(targets.c.value == flt.platform.value).exists()
        )
    if flt.created_from is not None:
        conditions.append(VideoProject.created_at >= _local_day_start(flt.created_from))
    if flt.created_to is not None:
        end = _local_day_start(flt.created_to + timedelta(days=1))
        conditions.append(VideoProject.created_at < end)
    total = session.scalar(select(func.count()).select_from(VideoProject).where(*conditions))
    items = session.scalars(
        select(VideoProject)
        .where(*conditions)
        .order_by(VideoProject.created_at.desc(), VideoProject.id.desc())
        .limit(PAGE_SIZE)
        .offset((page - 1) * PAGE_SIZE)
    ).all()
    return ProjectPage(list(items), page, PAGE_SIZE, total or 0)
