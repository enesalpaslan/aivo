"""Kimlik doğrulama uç noktaları (SRS 6.2)."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_db
from app.schemas.auth import RegisterRequest, UserOut
from app.services.users import create_business_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    body: RegisterRequest,
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> UserOut:
    """FR-01: yeni işletme hesabı (BUSINESS / Free / ACTIVE). Otomatik giriş yapılmaz."""
    user = create_business_user(db, clock, email=body.email, password=body.password)
    return UserOut.model_validate(user, from_attributes=True)
