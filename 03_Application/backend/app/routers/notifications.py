"""Bildirimler (FR-13b, c; T14.1)."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_db
from app.deps import require_business
from app.enums import NotificationType
from app.models.notification import Notification
from app.models.user import User
from app.services import notifications as service

router = APIRouter(prefix="/notifications", tags=["notifications"])
PAGE_SIZE = 20


class NotificationOut(BaseModel):
    id: int
    type: NotificationType
    related_id: int
    related_kind: str  # project | post | series | account
    created_at: datetime
    read_at: datetime | None


class NotificationPageOut(BaseModel):
    items: list[NotificationOut]
    unread_count: int
    page: int
    page_size: int
    total: int


def notification_out(n: Notification) -> NotificationOut:
    return NotificationOut(
        id=n.id,
        type=n.type,
        related_id=n.related_id,
        related_kind=service.RELATED_KIND[n.type],
        created_at=n.created_at,
        read_at=n.read_at,
    )


@router.get("")
def list_notifications(
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    page: Annotated[int, Query(ge=1)] = 1,
) -> NotificationPageOut:
    """FR-13b, c: en yeniden eskiye, sayfa başına 20; okunmamış sayısıyla."""
    items = service.list_for_user(
        db, user_id=user.id, limit=PAGE_SIZE, offset=(page - 1) * PAGE_SIZE
    )
    return NotificationPageOut(
        items=[notification_out(n) for n in items],
        unread_count=service.unread_count(db, user_id=user.id),
        page=page,
        page_size=PAGE_SIZE,
        total=service.count_for_user(db, user_id=user.id),
    )


@router.post("/{notification_id}/read")
def read_notification(
    notification_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> NotificationOut:
    """FR-13c: okundu işaretle; başkasınınki 404 (NFR-04b)."""
    n = service.mark_one_read(db, clock, user_id=user.id, notification_id=notification_id)
    return notification_out(n)
