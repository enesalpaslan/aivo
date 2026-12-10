"""Video projesi uç noktaları (SRS 6.2: /api/projects — BUSINESS, marka profili zorunlu)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_db
from app.deps import require_brand_profile, require_business
from app.models.brand_profile import BrandProfile
from app.models.user import User
from app.schemas.project import ProjectIn, ProjectOut
from app.services import projects as service

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", status_code=201)
def create_project(
    body: ProjectIn,
    request: Request,
    user: Annotated[User, Depends(require_business)],
    _profile: Annotated[BrandProfile, Depends(require_brand_profile)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> ProjectOut:
    """FR-05: geçerli istekte DRAFT proje (201)."""
    profiles = request.app.state.platform_profiles
    project = service.create_project(db, clock, user, body.model_dump(), profiles)
    return ProjectOut.model_validate(project, from_attributes=True)
