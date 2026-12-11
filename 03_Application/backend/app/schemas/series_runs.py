"""Seri çalıştırma geçmişi (FR-18e; T12.6)."""

from datetime import datetime

from pydantic import BaseModel

from app.enums import PostStatus, SeriesRunStatus


class SeriesRunOut(BaseModel):
    id: int
    slot_at: datetime
    topic_id: int | None
    topic_text: str | None
    status: SeriesRunStatus
    reason: str | None
    project_id: int | None
    post_id: int | None
    post_status: PostStatus | None
    created_at: datetime
    finished_at: datetime | None
