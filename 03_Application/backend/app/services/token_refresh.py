"""Platform belirteci yenileme (FR-22b, BR-23, K-107).

- Tick görevi (`refresh_due_accounts`): yenileme kimliği olan, süresi dolmamış ve son
  geçerliliğine en fazla 10 dk kalmış hesapları yeniler. Geçici hata → 5 dk sonra tekrar
  (`refresh_retry_at`); süre dolana kadar denenir. Kalıcı hata → hesap EXPIRED
  (`token_expires_at` şimdiye çekilir) + ACCOUNT_RECONNECT_REQUIRED bildirimi. Geçici hatalar
  süre dolana dek sürerse bildirim bir kez, süre dolduğunda oluşturulur.
- Yayın (`access_token_for`): belirteç dolmuşsa önce yenileme denenir; olmazsa kalıcı
  ACCOUNT_NOT_AVAILABLE (BR-09).

Sandbox hesaplarının yenileme kimliği yoktur; bu modül onlara dokunmaz (FR-22f).
"""

import logging
from datetime import datetime, timedelta
from typing import Protocol

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.adapters.base import PublishError, TokenGrant
from app.adapters.factory import AdapterFactory
from app.adapters.guard import call_platform
from app.clock import Clock
from app.enums import AccountStatus, NotificationType, Platform
from app.jobs.worker import JobSystem
from app.models.social_account import SocialAccount
from app.security import TokenCipher
from app.services.notifications import notify
from app.services.social_accounts import account_status

logger = logging.getLogger("aivo.token_refresh")

REFRESH_LEAD = timedelta(minutes=10)  # BR-23: son geçerlilikten en az 10 dk önce
RETRY_DELAY = timedelta(minutes=5)  # BR-23: geçici hatada 5 dk sonra
ACCOUNT_UNAVAILABLE = "ACCOUNT_NOT_AVAILABLE"  # BR-09: kalıcı (hesap yok / belirteç dolmuş)
TICK_TASK_NAME = "token_refresh"


class Refresher(Protocol):
    def refresh(self, *, platform: Platform, refresh_token: str) -> TokenGrant: ...


def _apply(cipher: TokenCipher, account: SocialAccount, grant: TokenGrant) -> None:
    account.token_encrypted = cipher.encrypt(grant.access_token)
    account.token_expires_at = grant.expires_at
    if grant.refresh_token:
        account.refresh_token_encrypted = cipher.encrypt(grant.refresh_token)
    account.refresh_retry_at = None


def _expire(session: Session, clock: Clock, account: SocialAccount, now: datetime) -> None:
    account.token_expires_at = min(account.token_expires_at, now - timedelta(microseconds=1))
    account.refresh_retry_at = None
    notify(
        session,
        clock,
        user_id=account.user_id,
        type=NotificationType.ACCOUNT_RECONNECT_REQUIRED,
        related_id=account.id,
    )
    logger.info("Hesap yeniden bağlanmalı", extra={"account_id": account.id})


def _try_refresh(
    cipher: TokenCipher, publisher: Refresher, account: SocialAccount
) -> PublishError | None:
    refresh_token = cipher.decrypt(account.refresh_token_encrypted or "")
    try:
        grant = call_platform(
            publisher.refresh, platform=account.platform, refresh_token=refresh_token
        )
    except PublishError as err:
        return err
    _apply(cipher, account, grant)
    return None


def refresh_due_accounts(
    session: Session, clock: Clock, cipher: TokenCipher, publisher: Refresher
) -> None:
    now = clock.now()
    candidates = session.scalars(
        select(SocialAccount).where(
            SocialAccount.refresh_token_encrypted.is_not(None),
            or_(
                SocialAccount.token_expires_at <= now + REFRESH_LEAD,
                SocialAccount.refresh_retry_at.is_not(None),
            ),
        )
    )
    for account in list(candidates):
        if account_status(account, now) is AccountStatus.EXPIRED:
            if account.refresh_retry_at is not None:  # geçici hatalar süreyi doldurdu
                _expire(session, clock, account, now)
            continue
        if account.refresh_retry_at is not None and now < account.refresh_retry_at:
            continue
        error = _try_refresh(cipher, publisher, account)
        if error is None:
            continue
        if error.transient:
            account.refresh_retry_at = now + RETRY_DELAY
        else:
            _expire(session, clock, account, now)
    session.flush()


def access_token_for(
    session: Session,
    clock: Clock,
    cipher: TokenCipher,
    publisher: Refresher,
    account: SocialAccount,
) -> str:
    """Yayın için geçerli erişim belirteci (BR-23 son cümle). Olmazsa kalıcı PublishError."""
    now = clock.now()
    if account_status(account, now) is AccountStatus.ACTIVE:
        return cipher.decrypt(account.token_encrypted)
    if account.refresh_token_encrypted is None or _try_refresh(cipher, publisher, account):
        raise PublishError(ACCOUNT_UNAVAILABLE, transient=False)
    session.flush()
    return cipher.decrypt(account.token_encrypted)


def register_token_refresh(jobs: JobSystem, factory: AdapterFactory, cipher: TokenCipher) -> None:
    clock = factory.clock

    def tick(session: Session, now: datetime) -> None:
        refresh_due_accounts(session, clock, cipher, factory.platform_publisher())

    jobs.add_tick_task(TICK_TASK_NAME, tick)
