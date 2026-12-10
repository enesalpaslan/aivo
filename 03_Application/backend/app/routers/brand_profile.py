"""Marka profili uç noktaları (SRS 6.2: GET/PUT /api/brand-profile — BUSINESS)."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_db
from app.deps import require_business
from app.models.user import User
from app.schemas.brand_profile import BrandProfileIn, BrandProfileOut
from app.services import brand_profile as service

router = APIRouter(prefix="/brand-profile", tags=["brand-profile"])


@router.get("")
def get_brand_profile(
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
) -> BrandProfileOut | None:
    """Profil yoksa `null` döner (K-18); frontend profil ekranına yönlendirir."""
    profile = service.get_profile(db, user)
    return (
        None if profile is None else BrandProfileOut.model_validate(profile, from_attributes=True)
    )


@router.put("")
def put_brand_profile(
    body: BrandProfileIn,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> BrandProfileOut:
    """Hesabın tek profilini oluşturur veya günceller (FR-15a)."""
    profile = service.save_profile(db, clock, user, body.model_dump())
    return BrandProfileOut.model_validate(profile, from_attributes=True)
