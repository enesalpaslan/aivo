"""Kimlik doğrulama uç noktaları (SRS 6.2)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.clock import Clock, get_clock
from app.db import get_db
from app.deps import current_session, current_user
from app.models.auth_session import AuthSession
from app.models.user import User
from app.schemas.auth import LoginRequest, LoginResponse, RegisterRequest, UserOut
from app.services import auth as auth_service
from app.services.users import create_business_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    body: RegisterRequest,
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> UserOut:
    """FR-01: yeni işletme hesabı (BUSINESS / Free / ACTIVE). Otomatik giriş yapılmaz."""
    user = create_business_user(db, clock, email=body.email, password=body.password)
    return UserOut.model_validate(user, from_attributes=True)


@router.post("/login")
def login(
    body: LoginRequest,
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> LoginResponse:
    """FR-02: 60 dakika geçerli oturum belirteci; BR-10 kilitleme."""
    result = auth_service.login(db, clock, email=body.email, password=body.password)
    return LoginResponse(
        token=result.token,
        expires_at=result.expires_at,
        user=UserOut.model_validate(result.user, from_attributes=True),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    auth: Annotated[AuthSession, Depends(current_session)],
    _user: Annotated[User, Depends(current_user)],  # askıdaki kullanıcı → ACCOUNT_SUSPENDED
    db: Annotated[Session, Depends(get_db)],
    clock: Annotated[Clock, Depends(get_clock)],
) -> Response:
    """FR-02e: belirteç sunucu tarafında geçersiz kılınır."""
    auth_service.logout(db, clock, auth)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me")
def me(user: Annotated[User, Depends(current_user)]) -> UserOut:
    """Oturumdaki kullanıcı (sayfa yenilenince rol bazlı yönlendirme için; K-17)."""
    return UserOut.model_validate(user, from_attributes=True)
