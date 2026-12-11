"""Sistem yöneticisi uçları (FR-14; T15.1)."""

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_db
from app.deps import require_admin
from app.enums import Plan, Role, UserStatus
from app.models.user import User
from app.services.admin_users import PAGE_SIZE, get_row, list_users, update_user

router = APIRouter(prefix="/admin", tags=["admin"])


class AccountOut(BaseModel):
    id: int
    email: str
    role: Role
    business_name: str | None
    plan: Plan
    status: UserStatus
    quota_used: int
    quota_limit: int
    active_series: int


class AccountPageOut(BaseModel):
    items: list[AccountOut]
    page: int
    page_size: int
    total: int


@router.get("/users")
def list_accounts(
    _: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
    status: UserStatus | None = None,
    page: Annotated[int, Query(ge=1)] = 1,
) -> AccountPageOut:
    """FR-14a: e-posta, işletme adı, plan, durum, bu ayki kota, aktif seri sayısı."""
    rows, total = list_users(db, clock, status=status, page=page)
    return AccountPageOut(
        items=[AccountOut(**vars(r)) for r in rows], page=page, page_size=PAGE_SIZE, total=total
    )


class AccountPatchIn(BaseModel):
    status: Any = None
    plan: Any = None


@router.patch("/users/{user_id}")
def patch_account(
    user_id: int,
    body: AccountPatchIn,
    admin: Annotated[User, Depends(require_admin)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> AccountOut:
    """FR-14b–d: durum (ACTIVE/SUSPENDED) ve/veya plan (FREE/PRO); kendini askıya alamaz."""
    user = update_user(db, clock, admin, user_id, body.model_dump())
    return AccountOut(**vars(get_row(db, clock, user)))
