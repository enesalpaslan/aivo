"""T2.1 — Kullanıcı modeli ve yönetici oluşturma (SRS 2.3, 6.4)."""

from datetime import UTC, datetime

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clock import FakeClock
from app.enums import NotificationType, Plan, Role, UserStatus
from app.errors import AppError
from app.models.notification import Notification
from app.models.user import User
from app.security import verify_password
from app.services import users as users_service
from app.services.users import create_admin, create_business_user

T0 = datetime(2026, 6, 1, 9, 0, tzinfo=UTC)
PASSWORD = "GucluParola1"


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(T0)


@pytest.mark.req("FR-03")
def test_create_admin(db: Session, clock: FakeClock) -> None:
    user = create_admin(db, clock, email="Admin@AIVO.test", password=PASSWORD)
    db.commit()
    stored = db.scalars(select(User)).one()
    assert stored.id == user.id
    assert stored.email == "admin@aivo.test"
    assert stored.role == Role.ADMIN
    assert stored.status == UserStatus.ACTIVE
    assert stored.plan == Plan.FREE
    assert stored.failed_login_count == 0
    assert stored.locked_until is None
    assert stored.created_at == T0


@pytest.mark.req("NFR-03")
def test_password_is_stored_hashed(db: Session, clock: FakeClock) -> None:
    user = create_admin(db, clock, email="admin@aivo.test", password=PASSWORD)
    assert user.password_hash != PASSWORD
    assert PASSWORD not in user.password_hash
    assert verify_password(PASSWORD, user.password_hash)


@pytest.mark.req("FR-01")
def test_duplicate_email_is_case_insensitive(db: Session, clock: FakeClock) -> None:
    create_admin(db, clock, email="admin@aivo.test", password=PASSWORD)
    db.commit()
    with pytest.raises(AppError) as exc:
        create_admin(db, clock, email="ADMIN@aivo.test", password=PASSWORD)
    assert exc.value.code == "EMAIL_ALREADY_EXISTS"
    assert exc.value.fields == {"email": "EMAIL_ALREADY_EXISTS"}


@pytest.mark.req("BR-11")
def test_weak_password_is_rejected(db: Session, clock: FakeClock) -> None:
    with pytest.raises(AppError) as exc:
        create_admin(db, clock, email="admin@aivo.test", password="zayif")
    assert exc.value.code == "VALIDATION_ERROR"
    assert exc.value.fields == {"password": "VALIDATION_ERROR"}
    assert db.scalars(select(User)).first() is None


@pytest.mark.req("FR-01")
def test_invalid_email_is_rejected(db: Session, clock: FakeClock) -> None:
    with pytest.raises(AppError) as exc:
        create_admin(db, clock, email="gecersiz", password=PASSWORD)
    assert exc.value.fields == {"email": "VALIDATION_ERROR"}


@pytest.mark.req("FR-01")
def test_email_is_unique_in_database(db: Session, clock: FakeClock) -> None:
    db.add_all(
        [
            User(email="x@aivo.test", password_hash="h", role=Role.BUSINESS, created_at=T0),
            User(email="x@aivo.test", password_hash="h", role=Role.BUSINESS, created_at=T0),
        ]
    )
    with pytest.raises(IntegrityError):
        db.commit()


@pytest.mark.req("NFR-06")
def test_notification_requires_existing_user(db: Session) -> None:
    db.add(
        Notification(user_id=999, type=NotificationType.RENDER_FAILED, related_id=1, created_at=T0)
    )
    with pytest.raises(IntegrityError):
        db.commit()


@pytest.mark.req("FR-13")
def test_notification_for_existing_user_is_accepted(db: Session, clock: FakeClock) -> None:
    user = create_admin(db, clock, email="admin@aivo.test", password=PASSWORD)
    db.add(
        Notification(
            user_id=user.id, type=NotificationType.RENDER_FAILED, related_id=1, created_at=T0
        )
    )
    db.commit()


@pytest.mark.req("FR-01")
def test_create_business_user(db: Session, clock: FakeClock) -> None:
    user = create_business_user(db, clock, email="elif@kahveci.test", password=PASSWORD)
    assert (user.role, user.plan, user.status) == (Role.BUSINESS, Plan.FREE, UserStatus.ACTIVE)


@pytest.mark.req("FR-01")
def test_concurrent_duplicate_maps_to_email_already_exists(
    db: Session, clock: FakeClock, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Ön kontrolü iki istek aynı anda geçerse benzersizlik kısıtı yine yakalanır."""
    create_business_user(db, clock, email="elif@kahveci.test", password=PASSWORD)
    db.commit()
    monkeypatch.setattr(users_service, "_email_taken", lambda _s, _e: False)
    with pytest.raises(AppError) as exc:
        create_business_user(db, clock, email="elif@kahveci.test", password=PASSWORD)
    assert exc.value.code == "EMAIL_ALREADY_EXISTS"
    db.rollback()
    assert db.scalar(select(func.count()).select_from(User)) == 1
