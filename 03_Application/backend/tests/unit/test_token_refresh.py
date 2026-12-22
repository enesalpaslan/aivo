"""T23.2 — belirteç yenileme (FR-22b, BR-23): süresi dolmadan yenile, geçici hatada 5 dk sonra
tekrar, kalıcı hatada EXPIRED + "Hesabı yeniden bağlayın" bildirimi."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.base import PublishError, TokenGrant
from app.clock import FakeClock
from app.enums import AccountStatus, NotificationType, Platform, Role
from app.models.notification import Notification
from app.models.social_account import SocialAccount
from app.models.user import User
from app.security import TokenCipher
from app.services.social_accounts import account_status
from app.services.token_refresh import (
    REFRESH_LEAD,
    RETRY_DELAY,
    access_token_for,
    refresh_due_accounts,
)

T0 = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)
CIPHER = TokenCipher(bytes(range(32)))
pytestmark = pytest.mark.req("FR-22", "BR-23")


class FakePublisher:
    def __init__(self, *outcomes: TokenGrant | PublishError) -> None:
        self.outcomes = list(outcomes)
        self.calls: list[str] = []

    def refresh(self, *, platform: Platform, refresh_token: str) -> TokenGrant:
        self.calls.append(refresh_token)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, PublishError):
            raise outcome
        return outcome


def _account(db: Session, *, expires_in: timedelta, refresh: str | None = "rt") -> SocialAccount:
    user = User(
        email=f"u{expires_in.total_seconds()}@x.test",
        password_hash="x",
        role=Role.BUSINESS,
        created_at=T0,
    )
    db.add(user)
    db.flush()
    account = SocialAccount(
        user_id=user.id,
        platform=Platform.YOUTUBE_SHORTS,
        platform_account_id=f"UC{user.id}",
        handle="@palermo",
        token_encrypted=CIPHER.encrypt("at"),
        token_expires_at=T0 + expires_in,
        refresh_token_encrypted=CIPHER.encrypt(refresh) if refresh else None,
        created_at=T0,
    )
    db.add(account)
    db.flush()
    return account


def _notifications(db: Session) -> list[Notification]:
    return list(db.scalars(select(Notification)))


def test_lead_and_retry_follow_br23() -> None:
    assert timedelta(minutes=10) == REFRESH_LEAD
    assert timedelta(minutes=5) == RETRY_DELAY


def test_refreshes_only_due_accounts_with_refresh_token(db: Session) -> None:
    due = _account(db, expires_in=timedelta(minutes=10))
    later = _account(db, expires_in=timedelta(minutes=11))
    sandbox = _account(db, expires_in=timedelta(minutes=5), refresh=None)  # DENEME: yenileme yok
    grant = TokenGrant("at2", T0 + timedelta(hours=1), "rt2")
    publisher = FakePublisher(grant)
    refresh_due_accounts(db, FakeClock(T0), CIPHER, publisher)
    assert publisher.calls == ["rt"]
    assert CIPHER.decrypt(due.token_encrypted) == "at2"
    assert due.refresh_token_encrypted is not None
    assert CIPHER.decrypt(due.refresh_token_encrypted) == "rt2"
    assert due.token_expires_at == T0 + timedelta(hours=1)
    assert CIPHER.decrypt(later.token_encrypted) == "at"
    assert CIPHER.decrypt(sandbox.token_encrypted) == "at"


def test_transient_error_retries_after_five_minutes(db: Session) -> None:
    account = _account(db, expires_in=timedelta(minutes=8))
    clock = FakeClock(T0)
    publisher = FakePublisher(
        PublishError("PLATFORM_5XX", transient=True), TokenGrant("at2", T0 + timedelta(hours=1))
    )
    refresh_due_accounts(db, clock, CIPHER, publisher)
    assert account.refresh_retry_at == T0 + RETRY_DELAY
    assert account_status(account, T0) is AccountStatus.ACTIVE
    clock.advance(timedelta(minutes=4))
    refresh_due_accounts(db, clock, CIPHER, publisher)
    assert len(publisher.calls) == 1  # henüz zamanı gelmedi
    clock.advance(timedelta(minutes=1))
    refresh_due_accounts(db, clock, CIPHER, publisher)
    assert len(publisher.calls) == 2
    assert account.refresh_retry_at is None
    assert CIPHER.decrypt(account.refresh_token_encrypted or "") == "rt"  # dönmediyse eskisi kalır
    assert _notifications(db) == []


def test_permanent_error_expires_account_and_notifies(db: Session) -> None:
    account = _account(db, expires_in=timedelta(minutes=9))
    publisher = FakePublisher(PublishError("PLATFORM_4XX", transient=False))
    refresh_due_accounts(db, FakeClock(T0), CIPHER, publisher)
    assert account_status(account, T0) is AccountStatus.EXPIRED
    [note] = _notifications(db)
    assert (note.type, note.related_id, note.user_id) == (
        NotificationType.ACCOUNT_RECONNECT_REQUIRED,
        account.id,
        account.user_id,
    )


def test_transient_errors_until_expiry_notify_once(db: Session) -> None:
    account = _account(db, expires_in=timedelta(minutes=3))
    clock = FakeClock(T0)
    publisher = FakePublisher(*[PublishError("PLATFORM_TIMEOUT", transient=True)] * 2)
    refresh_due_accounts(db, clock, CIPHER, publisher)
    clock.advance(timedelta(minutes=6))  # süre doldu, deneme yapılmaz
    refresh_due_accounts(db, clock, CIPHER, publisher)
    refresh_due_accounts(db, clock, CIPHER, publisher)
    assert len(publisher.calls) == 1
    assert account_status(account, clock.now()) is AccountStatus.EXPIRED
    assert len(_notifications(db)) == 1
    assert account.refresh_retry_at is None


def test_publish_refreshes_expired_token_first(db: Session) -> None:
    """BR-23 son cümle: yayın başlarken belirteç dolmuşsa önce yenileme denenir."""
    account = _account(db, expires_in=-timedelta(minutes=1))
    publisher = FakePublisher(TokenGrant("at2", T0 + timedelta(hours=1), "rt2"))
    assert access_token_for(db, FakeClock(T0), CIPHER, publisher, account) == "at2"
    assert account_status(account, T0) is AccountStatus.ACTIVE


def test_publish_with_valid_token_does_not_refresh(db: Session) -> None:
    account = _account(db, expires_in=timedelta(hours=1))
    publisher = FakePublisher()
    assert access_token_for(db, FakeClock(T0), CIPHER, publisher, account) == "at"
    assert publisher.calls == []


@pytest.mark.parametrize(
    "outcome",
    [
        None,
        PublishError("PLATFORM_4XX", transient=False),
        PublishError("PLATFORM_5XX", transient=True),
    ],
)
def test_publish_with_unrefreshable_expired_token_is_permanent(
    db: Session, outcome: PublishError | None
) -> None:
    account = _account(db, expires_in=-timedelta(minutes=1), refresh="rt" if outcome else None)
    publisher = FakePublisher(*([outcome] if outcome else []))
    with pytest.raises(PublishError) as err:
        access_token_for(db, FakeClock(T0), CIPHER, publisher, account)
    assert err.value.error_code == "ACCOUNT_NOT_AVAILABLE"  # BR-09: kalıcı
    assert err.value.transient is False
