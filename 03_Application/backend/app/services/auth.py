"""Giriş, çıkış ve hesap kilitleme (FR-02, BR-10).

Başarısız giriş sayacı hata yanıtıyla birlikte kalıcı olmalıdır; istek oturumu
hata hâlinde geri alındığı için bu servis hata fırlatmadan önce açıkça commit eder.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import cache

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import Clock
from app.enums import UserStatus
from app.errors import AppError
from app.models.auth_session import AuthSession
from app.models.user import User
from app.rules.account import normalize_email
from app.security import hash_password, hash_session_token, new_session_token, verify_password

SESSION_TTL = timedelta(minutes=60)  # FR-02a
MAX_FAILED_LOGINS = 5  # BR-10
LOCK_DURATION = timedelta(minutes=15)  # BR-10


@dataclass(frozen=True)
class LoginResult:
    token: str
    expires_at: datetime
    user: User


@cache
def _dummy_hash() -> str:
    # Hesap yoksa da bir bcrypt doğrulaması yapılır; yanıt süresi hesabın varlığını sızdırmaz.
    return hash_password("hesap-yok-Parola1")


def _reject(session: Session, code: str) -> AppError:
    session.commit()  # sayaç/kilit değişiklikleri hata yanıtına rağmen kalıcı
    return AppError(code)


def login(session: Session, clock: Clock, *, email: str, password: str) -> LoginResult:
    now = clock.now()
    user = session.scalar(select(User).where(User.email == normalize_email(email)))
    if user is None:
        verify_password(password, _dummy_hash())
        raise AppError("INVALID_CREDENTIALS")

    if user.locked_until is not None:
        if now < user.locked_until:
            raise AppError("ACCOUNT_LOCKED")  # kilit süresi uzamaz, sayaç değişmez
        user.locked_until = None  # kilidin sona ermesi sayacı sıfırlar
        user.failed_login_count = 0

    if not verify_password(password, user.password_hash):
        user.failed_login_count += 1
        if user.failed_login_count >= MAX_FAILED_LOGINS:
            user.locked_until = now + LOCK_DURATION
            raise _reject(session, "ACCOUNT_LOCKED")
        raise _reject(session, "INVALID_CREDENTIALS")

    if user.status == UserStatus.SUSPENDED:
        raise _reject(session, "ACCOUNT_SUSPENDED")

    user.failed_login_count = 0
    token = new_session_token()
    expires_at = now + SESSION_TTL
    session.add(
        AuthSession(
            user_id=user.id,
            token_hash=hash_session_token(token),
            created_at=now,
            expires_at=expires_at,
            revoked_at=None,
        )
    )
    session.flush()
    return LoginResult(token=token, expires_at=expires_at, user=user)


def resolve_session(session: Session, clock: Clock, token: str) -> AuthSession | None:
    """Geçerli (süresi dolmamış, çıkış yapılmamış) oturum; yoksa None."""
    if not token:
        return None
    auth = session.scalar(
        select(AuthSession).where(AuthSession.token_hash == hash_session_token(token))
    )
    if auth is None or auth.revoked_at is not None or clock.now() >= auth.expires_at:
        return None
    return auth


def logout(session: Session, clock: Clock, auth: AuthSession) -> None:
    auth.revoked_at = clock.now()
