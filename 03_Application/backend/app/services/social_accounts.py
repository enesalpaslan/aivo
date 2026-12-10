"""Sosyal hesap bağlama (FR-04a–c, NFR-03b/c, UC-01).

Akış: `begin_connect` tek kullanımlık `state` üretir (yalnızca SHA-256 özeti saklanır,
10 dk geçerli) ve platformun yetkilendirme URL'sini döner. Platform kullanıcıyı
`REDIRECT_PATH` (frontend) sayfasına `code` ve `state` ile döndürür; o sayfa
`complete_connect`'i (GET /api/social-accounts/callback) oturum belirteciyle çağırır.
Kararlar: K-35.
"""

import logging
from collections.abc import Callable
from datetime import datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.adapters.base import AuthorizedAccount, PlatformPublisher, PublishError
from app.adapters.guard import call_platform
from app.clock import Clock
from app.enums import AccountStatus, Platform
from app.errors import AppError
from app.models.social_account import OAuthState, SocialAccount
from app.models.user import User
from app.security import TokenCipher, hash_session_token, new_session_token

logger = logging.getLogger("aivo.social_accounts")

REDIRECT_PATH = "/sosyal-hesaplar/geri-donus"
STATE_TTL = timedelta(minutes=10)
_STATE_ERROR = {"state": "VALIDATION_ERROR"}


def account_status(account: SocialAccount, now: datetime) -> AccountStatus:
    """FR-04b: son geçerlilik zamanı **geçmiş** hesap EXPIRED (tam sınır anı ACTIVE)."""
    return AccountStatus.EXPIRED if now > account.token_expires_at else AccountStatus.ACTIVE


def list_accounts(session: Session, user: User) -> list[SocialAccount]:
    stmt = (
        select(SocialAccount)
        .where(SocialAccount.user_id == user.id)
        .order_by(SocialAccount.created_at.desc(), SocialAccount.id.desc())
    )
    return list(session.scalars(stmt))


def begin_connect(
    session: Session, clock: Clock, publisher: PlatformPublisher, user: User, platform: Platform
) -> str:
    now = clock.now()
    session.execute(
        delete(OAuthState).where(OAuthState.user_id == user.id, OAuthState.expires_at < now)
    )
    state = new_session_token()
    session.add(
        OAuthState(
            state_hash=hash_session_token(state),
            user_id=user.id,
            platform=platform,
            expires_at=now + STATE_TTL,
        )
    )
    session.flush()
    return publisher.authorize_url(platform=platform, state=state, redirect_uri=REDIRECT_PATH)


def _consume_state(session: Session, clock: Clock, user: User, state: str) -> Platform:
    row = session.scalar(
        select(OAuthState).where(OAuthState.state_hash == hash_session_token(state))
    )
    if row is None or row.user_id != user.id or clock.now() > row.expires_at:
        logger.warning("OAuth state doğrulanamadı", extra={"user_id": user.id})
        raise AppError("VALIDATION_ERROR", fields=_STATE_ERROR)
    platform = row.platform
    session.delete(row)
    session.flush()
    return platform


def _exchange(publisher: PlatformPublisher, platform: Platform, code: str) -> AuthorizedAccount:
    try:
        return call_platform(
            publisher.exchange_code, platform=platform, code=code, redirect_uri=REDIRECT_PATH
        )
    except PublishError as err:
        if err.transient:
            raise AppError("INTERNAL_ERROR") from None  # UC-01 E4 (K-35)
        raise AppError("VALIDATION_ERROR", fields={"code": "VALIDATION_ERROR"}) from None


def connect_account(
    session: Session,
    clock: Clock,
    cipher: TokenCipher,
    user: User,
    platform: Platform,
    auth: AuthorizedAccount,
) -> SocialAccount:
    """FR-04c karar tablosu: yeni → oluştur; aynı kullanıcıda EXPIRED → yenile; diğer → 409."""
    existing = session.scalar(
        select(SocialAccount).where(
            SocialAccount.platform == platform,
            SocialAccount.platform_account_id == auth.platform_account_id,
        )
    )
    now = clock.now()
    if existing is None:
        existing = SocialAccount(
            user_id=user.id,
            platform=platform,
            platform_account_id=auth.platform_account_id,
            created_at=now,
        )
        session.add(existing)
    elif existing.user_id != user.id or account_status(existing, now) is AccountStatus.ACTIVE:
        raise AppError("ACCOUNT_ALREADY_CONNECTED")
    existing.handle = auth.handle
    existing.token_encrypted = cipher.encrypt(auth.access_token)
    existing.token_expires_at = auth.expires_at
    session.flush()
    return existing


def complete_connect(
    session: Session,
    clock: Clock,
    cipher: TokenCipher,
    publisher: PlatformPublisher,
    user: User,
    *,
    code: str,
    state: str,
) -> SocialAccount:
    platform = _consume_state(session, clock, user, state)
    auth = _exchange(publisher, platform, code)
    return connect_account(session, clock, cipher, user, platform, auth)


# --- Kaldırma (FR-04d) -------------------------------------------------------

RemovalHook = Callable[[Session, SocialAccount, datetime], None]

# Hesap silinmeden önce, aynı işlemde çalışır. T9.5: hesabın PUBLISHING dışındaki aktif
# yayınlarını CANCELLED + bildirim; T11.2: hesabı kullanan serileri PAUSED + bildirim.
REMOVAL_HOOKS: list[RemovalHook] = []


def remove_account(session: Session, clock: Clock, account: SocialAccount) -> None:
    now = clock.now()
    for hook in REMOVAL_HOOKS:
        hook(session, account, now)
    session.delete(account)
    session.flush()
