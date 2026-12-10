"""Kimlik doğrulama istek/yanıt şemaları.

Biçim kuralları (FR-01a, BR-11) şemada değil serviste denetlenir; böylece tüm hatalı
alanlar tek yanıtta `fields` içinde döner. Bilinmeyen alanlar (ör. `role`) yok sayılır.
"""

from datetime import datetime

from pydantic import BaseModel

from app.enums import Plan, Role, UserStatus


class RegisterRequest(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    role: Role
    plan: Plan
    status: UserStatus


class LoginRequest(BaseModel):
    email: str
    password: str


class LoginResponse(BaseModel):
    token: str
    expires_at: datetime
    user: UserOut
