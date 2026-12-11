"""Sosyal hesap uçları (SRS 6.2; FR-04a–c, NFR-03c — belirteç hiçbir yanıtta yok)."""

from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.adapters.factory import AdapterFactory, get_adapters
from app.clock import Clock, get_clock
from app.db import get_db
from app.deps import get_owned_or_404, require_business
from app.enums import AccountStatus, Platform
from app.models.social_account import SocialAccount
from app.models.user import User
from app.security import TokenCipher
from app.services import post_links  # noqa: F401 — FR-04d kaldırma kancasını kaydeder
from app.services import series as _series  # noqa: F401 — FR-04d seri kancası
from app.services.social_accounts import (
    account_status,
    begin_connect,
    complete_connect,
    list_accounts,
    remove_account,
)

router = APIRouter(prefix="/social-accounts", tags=["social-accounts"])


class ConnectIn(BaseModel):
    platform: Platform


class ConnectOut(BaseModel):
    authorization_url: str


class SocialAccountOut(BaseModel):
    id: int
    platform: Platform
    handle: str
    status: AccountStatus
    token_expires_at: datetime
    created_at: datetime


def _out(account: SocialAccount, now: datetime) -> SocialAccountOut:
    return SocialAccountOut(
        id=account.id,
        platform=account.platform,
        handle=account.handle,
        status=account_status(account, now),
        token_expires_at=account.token_expires_at,
        created_at=account.created_at,
    )


def get_cipher(request: Request) -> TokenCipher:
    return TokenCipher.from_settings(request.app.state.settings)


@router.get("")
def list_social_accounts(
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> list[SocialAccountOut]:
    now = clock.now()
    return [_out(a, now) for a in list_accounts(db, user)]


@router.post("/connect")
def connect(
    body: ConnectIn,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
    adapters: Annotated[AdapterFactory, Depends(get_adapters)],
) -> ConnectOut:
    url = begin_connect(db, clock, adapters.platform_publisher(), user, body.platform)
    return ConnectOut(authorization_url=url)


@router.get("/callback")
def callback(
    code: Annotated[str, Query(min_length=1, max_length=2000)],
    state: Annotated[str, Query(min_length=1, max_length=200)],
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
    adapters: Annotated[AdapterFactory, Depends(get_adapters)],
    cipher: Annotated[TokenCipher, Depends(get_cipher)],
) -> SocialAccountOut:
    account = complete_connect(
        db, clock, cipher, adapters.platform_publisher(), user, code=code, state=state
    )
    return _out(account, clock.now())


@router.delete("/{account_id}", status_code=204)
def delete_account(
    account_id: int,
    user: Annotated[User, Depends(require_business)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> Response:
    """FR-04d: bağlantıyı kaldır (yayın/seri etkileri `REMOVAL_HOOKS` ile)."""
    remove_account(db, clock, get_owned_or_404(db, SocialAccount, account_id, user))
    return Response(status_code=204)
