"""Marka profili oluşturma/güncelleme (FR-15a, BR-12).

Güncelleme yalnızca sonraki üretim ve kayıtları etkiler (FR-15d): profil
okunurken o anki değer kullanılır, eski içerik yeniden denetlenmez.
"""

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import Clock
from app.enums import Sector, Tone
from app.errors import AppError
from app.models.brand_profile import BrandProfile
from app.models.user import User
from app.rules.brand import normalize_brand_profile, validate_brand_profile


def get_profile(session: Session, user: User) -> BrandProfile | None:
    return session.scalar(select(BrandProfile).where(BrandProfile.user_id == user.id))


def save_profile(session: Session, clock: Clock, user: User, data: dict[str, Any]) -> BrandProfile:
    errors = validate_brand_profile(data)
    if errors:
        raise AppError("VALIDATION_ERROR", fields=errors)
    values = normalize_brand_profile(data)
    now = clock.now()
    profile = get_profile(session, user)
    if profile is None:
        profile = BrandProfile(user_id=user.id, created_at=now)
        session.add(profile)
    profile.business_name = values["business_name"]
    profile.sector = Sector(values["sector"])
    profile.audience = values["audience"]
    profile.tone = Tone(values["tone"])
    profile.cta = values["cta"]
    profile.banned_words = values["banned_words"]
    profile.updated_at = now
    session.flush()
    return profile
