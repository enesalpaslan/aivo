"""Oturumdaki işletme hesabına ait özet uçlar (SRS 6.2: GET /api/me/quota — BUSINESS)."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_db
from app.deps import require_business
from app.models.user import User
from app.services.quota import get_quota

router = APIRouter(prefix="/me", tags=["me"])


class QuotaOut(BaseModel):
    plan: str
    used: int
    limit: int
    period_start: datetime


@router.get("/quota")
def read_quota(
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> QuotaOut:
    """BR-03: bu ayki render kullanımı ve plan kotası."""
    q = get_quota(db, clock, user)
    return QuotaOut(plan=q.plan, used=q.used, limit=q.limit, period_start=q.period_start)
