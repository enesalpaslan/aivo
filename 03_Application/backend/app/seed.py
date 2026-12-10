"""Manuel test / demo verisi (tools/seed_demo.py çağırır).

Hesaplar `.env`'deki `DEMO_*` değişkenlerinden okunur (örnekleri `.env.example`'da).
Tekrar çalıştırılabilir: hesap varsa parolası güncellenir, kilidi açılır ve ACTIVE
yapılır; böylece her manuel test aynı başlangıç durumundan başlar. Faz ilerledikçe
(marka profili, projeler…) genişletilir.
"""

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import Clock
from app.config import ROOT_DIR
from app.enums import Role, UserStatus
from app.errors import AppError
from app.models.user import User
from app.rules.account import is_valid_password, normalize_email
from app.security import hash_password
from app.services.users import create_admin, create_business_user

DEMO_BUSINESS_NAME = "Elif'in Kahvecisi"  # kurgusal; marka profili Faz 3'te eklenir


class DemoSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="DEMO_", env_file=ROOT_DIR / ".env", env_file_encoding="utf-8", extra="ignore"
    )

    admin_email: str
    admin_password: SecretStr
    business_email: str
    business_password: SecretStr


def _upsert(session: Session, clock: Clock, email: str, password: str, role: Role) -> str:
    existing = session.scalar(select(User).where(User.email == normalize_email(email)))
    if existing is None:
        create = create_admin if role == Role.ADMIN else create_business_user
        user = create(session, clock, email=email, password=password)
        return f"oluşturuldu: {user.email} ({role})"
    if not is_valid_password(password):
        raise AppError("VALIDATION_ERROR", fields={"password": "VALIDATION_ERROR"})
    existing.password_hash = hash_password(password)
    existing.role = role
    existing.status = UserStatus.ACTIVE
    existing.failed_login_count = 0
    existing.locked_until = None
    return f"sıfırlandı: {existing.email} ({role})"


def seed_demo(session: Session, clock: Clock, demo: DemoSettings) -> list[str]:
    """Demo hesaplarını oluşturur/sıfırlar; parola içermeyen bir rapor döner."""
    return [
        _upsert(
            session, clock, demo.admin_email, demo.admin_password.get_secret_value(), Role.ADMIN
        ),
        _upsert(
            session,
            clock,
            demo.business_email,
            demo.business_password.get_secret_value(),
            Role.BUSINESS,
        ),
    ]
