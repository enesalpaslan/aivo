"""Uygulama içi bildirim (SRS 6.4: id, user_id, type, related_id, created_at, read_at)."""

from datetime import datetime

from sqlalchemy import Enum, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.enums import NotificationType


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (Index("ix_notifications_user_read", "user_id", "read_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    # users tablosu Faz 2'de (T2.1) gelir; yabancı anahtar o göçte eklenir.
    user_id: Mapped[int]
    type: Mapped[NotificationType] = mapped_column(
        Enum(NotificationType, native_enum=False, length=32)
    )
    related_id: Mapped[int]
    created_at: Mapped[datetime]
    read_at: Mapped[datetime | None]
