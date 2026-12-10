"""Ortak FastAPI bağımlılıkları: kimlik doğrulama ve yetkilendirme (FR-03, NFR-04).

Her korumalı uç nokta şu üçünden birini kullanır (tests/api/test_access_matrix.py):
- `current_user`      — giriş yapmış herhangi bir rol (ör. çıkış, /auth/me)
- `require_business`  — içerik işlemleri; ADMIN → 403
- `require_admin`     — yönetim işlemleri; BUSINESS → 403
Başka hesabın kaynağı `get_owned_or_404` ile 404 olarak görünür (varlık sızmaz).
"""

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import Base, get_db
from app.enums import Role, UserStatus
from app.errors import AppError
from app.models.auth_session import AuthSession
from app.models.user import User
from app.services.auth import resolve_session


def bearer_token(request: Request) -> str:
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    return token.strip() if scheme.lower() == "bearer" else ""


def current_session(
    token: Annotated[str, Depends(bearer_token)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> AuthSession:
    """NFR-04a: belirteç yok/geçersiz/süresi dolmuş/çıkış yapılmış → 401 UNAUTHENTICATED."""
    auth = resolve_session(db, clock, token)
    if auth is None:
        raise AppError("UNAUTHENTICATED")
    return auth


def current_user(
    auth: Annotated[AuthSession, Depends(current_session)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """FR-14b: askıya alınmış kullanıcının mevcut belirteci → 403 ACCOUNT_SUSPENDED."""
    user = db.get(User, auth.user_id)
    if user is None:  # pragma: no cover — oturum kullanıcıyla birlikte silinir (CASCADE)
        raise AppError("UNAUTHENTICATED")
    if user.status == UserStatus.SUSPENDED:
        raise AppError("ACCOUNT_SUSPENDED")
    return user


def require_business(user: Annotated[User, Depends(current_user)]) -> User:
    if user.role != Role.BUSINESS:
        raise AppError("FORBIDDEN")
    return user


def require_admin(user: Annotated[User, Depends(current_user)]) -> User:
    if user.role != Role.ADMIN:
        raise AppError("FORBIDDEN")
    return user


def get_owned_or_404[OwnedT: Base](
    db: Session, model: type[OwnedT], item_id: int, user: User
) -> OwnedT:
    """NFR-04b: yok veya başkasına ait → aynı 404 NOT_FOUND."""
    item = db.get(model, item_id)
    if item is None or getattr(item, "user_id", None) != user.id:
        raise AppError("NOT_FOUND")
    return item
