"""Platform açıklaması (SRS 6.4 Caption: project_id, platform, text, hashtags).

Her proje ve hedef platform için en fazla bir kayıt (FR-09).
"""

from sqlalchemy import JSON, Enum, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.enums import Platform


class Caption(Base):
    __tablename__ = "captions"
    __table_args__ = (UniqueConstraint("project_id", "platform"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(
        ForeignKey("video_projects.id", ondelete="CASCADE"), index=True
    )
    platform: Mapped[Platform] = mapped_column(Enum(Platform, native_enum=False, length=24))
    text: Mapped[str] = mapped_column(String(2200))
    hashtags: Mapped[list[str]] = mapped_column(JSON, default=list)
