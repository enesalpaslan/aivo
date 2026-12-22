"""Planlı yayın ve yayın denemesi (SRS 6.4 ScheduledPost, PublishAttempt; FR-10…FR-12).

Durum değişikliği yalnızca `app/rules/post_states.next_status` ile yapılır.
Sosyal hesap silinebildiği için (K-36) hesap bağlantısı boş kalabilir; platform ve
kullanıcı adı yayın kaydına kopyalanır (geçmiş listesi ve bildirimler için, K-37).
"""

from datetime import datetime

from sqlalchemy import Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base
from app.enums import AttemptResult, Platform, PostStatus


class ScheduledPost(Base):
    __tablename__ = "scheduled_posts"

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("video_projects.id", ondelete="CASCADE"), index=True
    )
    social_account_id: Mapped[int | None] = mapped_column(
        ForeignKey("social_accounts.id", ondelete="SET NULL"), index=True
    )
    platform: Mapped[Platform] = mapped_column(Enum(Platform, native_enum=False, length=24))
    account_handle: Mapped[str] = mapped_column(String(100))
    scheduled_at: Mapped[datetime] = mapped_column(index=True)
    caption_text: Mapped[str] = mapped_column(String(2200))
    status: Mapped[PostStatus] = mapped_column(
        Enum(PostStatus, native_enum=False, length=20), index=True
    )
    attempt_count: Mapped[int] = mapped_column(default=0)
    next_attempt_at: Mapped[datetime | None]
    platform_post_id: Mapped[str | None] = mapped_column(String(200))
    platform_url: Mapped[str | None] = mapped_column(String(500))
    # v2.0 (K-106, FR-22e): platformun yüklemeden sonra bildirdiği görünürlük (ör. private)
    platform_visibility: Mapped[str | None] = mapped_column(String(24), default=None)
    created_at: Mapped[datetime]

    attempts: Mapped[list["PublishAttempt"]] = relationship(
        back_populates="post",
        order_by="PublishAttempt.attempt_no",
        cascade="all, delete-orphan",
    )


class PublishAttempt(Base):
    __tablename__ = "publish_attempts"
    # FR-12e: aynı yayın için aynı numaralı ikinci deneme açılamaz
    __table_args__ = (UniqueConstraint("post_id", "attempt_no"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    post_id: Mapped[int] = mapped_column(
        ForeignKey("scheduled_posts.id", ondelete="CASCADE"), index=True
    )
    attempt_no: Mapped[int]
    started_at: Mapped[datetime]
    result: Mapped[AttemptResult | None] = mapped_column(
        Enum(AttemptResult, native_enum=False, length=20)
    )
    error_code: Mapped[str | None] = mapped_column(String(40))

    post: Mapped[ScheduledPost] = relationship(back_populates="attempts")
