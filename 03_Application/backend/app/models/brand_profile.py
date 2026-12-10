"""Marka profili (SRS 6.4: user_id benzersiz, business_name, sector, audience,
tone, cta, banned_words). Hesap başına tek profil (FR-15a)."""

from datetime import datetime

from sqlalchemy import JSON, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.enums import Sector, Tone


class BrandProfile(Base):
    __tablename__ = "brand_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    business_name: Mapped[str] = mapped_column(String(80))
    sector: Mapped[Sector] = mapped_column(Enum(Sector, native_enum=False, length=16))
    audience: Mapped[str] = mapped_column(String(300))
    tone: Mapped[Tone] = mapped_column(Enum(Tone, native_enum=False, length=16))
    cta: Mapped[str | None] = mapped_column(String(80))
    banned_words: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]
