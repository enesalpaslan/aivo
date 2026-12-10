"""Sosyal hesap ve OAuth state kayıtları (SRS 6.4 SocialAccount; FR-04a–c, NFR-03b).

Durum (ACTIVE/EXPIRED) saklanmaz; `token_expires_at` ve uygulama saatinden türetilir
(`services.social_accounts.account_status`). Belirteç yalnızca şifreli tutulur.
"""

from datetime import datetime

from sqlalchemy import Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.enums import Platform


class SocialAccount(Base):
    __tablename__ = "social_accounts"
    # FR-04c: bir platform hesabı sistem genelinde yalnızca bir kayıtta
    __table_args__ = (UniqueConstraint("platform", "platform_account_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    platform: Mapped[Platform] = mapped_column(Enum(Platform, native_enum=False, length=24))
    platform_account_id: Mapped[str] = mapped_column(String(200))
    handle: Mapped[str] = mapped_column(String(100))
    token_encrypted: Mapped[str] = mapped_column(String(2000))
    token_expires_at: Mapped[datetime]
    created_at: Mapped[datetime]


class OAuthState(Base):
    """Bağlama başlatıldığında üretilen tek kullanımlık `state` (yalnızca özeti saklanır)."""

    __tablename__ = "oauth_states"

    id: Mapped[int] = mapped_column(primary_key=True)
    state_hash: Mapped[str] = mapped_column(String(64), unique=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    platform: Mapped[Platform] = mapped_column(Enum(Platform, native_enum=False, length=24))
    expires_at: Mapped[datetime]
