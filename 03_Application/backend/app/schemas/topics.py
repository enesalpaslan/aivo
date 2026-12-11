"""Konu kuyruğu istek/yanıt şemaları (FR-17a). Tür zorlaması yapılmaz."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel


class TopicIn(BaseModel):
    text: Any = None


class TopicMoveIn(BaseModel):
    position: Any = None  # 1 tabanlı kuyruk sırası


class TopicOut(BaseModel):
    id: int
    text: str
    status: str
    position: int | None  # QUEUED için 1 tabanlı sıra; IN_PROGRESS için boş
    published_at: datetime | None
    created_at: datetime


class TopicSuggestionsOut(BaseModel):
    suggestions: list[str]
