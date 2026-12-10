"""Kullanıcı oluşturma (SRS 2.3; kayıt uç noktası T2.2'de bunu kullanır)."""

from sqlalchemy import select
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
    if session.scalar(select(User.id).where(User.email == normalized)) is not None:
        raise AppError("EMAIL_ALREADY_EXISTS", fields={"email": "EMAIL_ALREADY_EXISTS"})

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
    session.add(user)
    session.flush()
    return user


def create_admin(session: Session, clock: Clock, *, email: str, password: str) -> User:
    """Yalnızca kurulum komutundan çağrılır; ADMIN kayıt ekranından oluşturulamaz."""
    return _create_user(session, clock, email=email, password=password, role=Role.ADMIN)
