"""Ortak FastAPI bağımlılıkları (kimlik doğrulama). Rol kontrolleri T2.4'te eklenir."""

from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_db
from app.errors import AppError
from app.models.auth_session import AuthSession
from app.services.auth import resolve_session


def bearer_token(request: Request) -> str:
    scheme, _, token = request.headers.get("Authorization", "").partition(" ")
    return token.strip() if scheme.lower() == "bearer" else ""


def current_session(
    token: Annotated[str, Depends(bearer_token)],
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> AuthSession:
    """NFR-04: belirteç yok/geçersiz/süresi dolmuş/çıkış yapılmış → 401 UNAUTHENTICATED."""
    auth = resolve_session(db, clock, token)
    if auth is None:
        raise AppError("UNAUTHENTICATED")
    return auth
