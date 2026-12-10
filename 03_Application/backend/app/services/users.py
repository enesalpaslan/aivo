"""Kullanıcı oluşturma (SRS 2.3; kayıt uç noktası T2.2'de bunu kullanır)."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clock import Clock
from app.enums import Plan, Role, UserStatus
from app.errors import AppError
from app.models.user import User
from app.rules.account import is_valid_email, is_valid_password, normalize_email
from app.security import hash_password


def _create_user(session: Session, clock: Clock, *, email: str, password: str, role: Role) -> User:
    fields: dict[str, str] = {}
    if not is_valid_email(email.strip()):
        fields["email"] = "VALIDATION_ERROR"
    if not is_valid_password(password):
        fields["password"] = "VALIDATION_ERROR"  # noqa: S105 — alan adı, parola değil
    if fields:
        raise AppError("VALIDATION_ERROR", fields=fields)

    normalized = normalize_email(email)
    if _email_taken(session, normalized):
        raise _email_exists()

    user = User(
        email=normalized,
        password_hash=hash_password(password),
        role=role,
        plan=Plan.FREE,
        status=UserStatus.ACTIVE,
        failed_login_count=0,
        locked_until=None,
        created_at=clock.now(),
    )
    try:
        # Eşzamanlı iki kayıt ön kontrolü birlikte geçerse benzersizlik kısıtı yakalar.
        with session.begin_nested():
            session.add(user)
    except IntegrityError:
        raise _email_exists() from None
    return user


def _email_taken(session: Session, normalized_email: str) -> bool:
    return session.scalar(select(User.id).where(User.email == normalized_email)) is not None


def _email_exists() -> AppError:
    return AppError("EMAIL_ALREADY_EXISTS", fields={"email": "EMAIL_ALREADY_EXISTS"})


def create_business_user(session: Session, clock: Clock, *, email: str, password: str) -> User:
    """FR-01: kayıt ekranından yalnızca BUSINESS / Free / ACTIVE hesap oluşur."""
    return _create_user(session, clock, email=email, password=password, role=Role.BUSINESS)


def create_admin(session: Session, clock: Clock, *, email: str, password: str) -> User:
    """Yalnızca kurulum komutundan çağrılır; ADMIN kayıt ekranından oluşturulamaz."""
    return _create_user(session, clock, email=email, password=password, role=Role.ADMIN)
