"""T2.6 — Demo veri (tools/seed_demo.py → app.seed)."""

from datetime import UTC, datetime, timedelta

import pytest
from pydantic import SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import FakeClock
from app.enums import Plan, Role, UserStatus
from app.errors import AppError
from app.models.user import User
from app.security import verify_password
from app.seed import DemoSettings, seed_demo

T0 = datetime(2026, 6, 1, 9, 0, tzinfo=UTC)


def _demo(**overrides: str) -> DemoSettings:
    values = {
        "admin_email": "admin@aivo.test",
        "admin_password": "DemoAdmin2026",
        "business_email": "elif@kahveci.test",
        "business_password": "DemoKahve2026",
        **overrides,
    }
    return DemoSettings(
        _env_file=None,  # type: ignore[call-arg]
        **{k: SecretStr(v) if "password" in k else v for k, v in values.items()},
    )


def _users(db: Session) -> dict[str, User]:
    return {u.email: u for u in db.scalars(select(User))}


@pytest.mark.req("FR-01", "FR-03")
def test_seed_creates_admin_and_business(db: Session) -> None:
    report = seed_demo(db, FakeClock(T0), _demo())
    db.commit()
    users = _users(db)
    assert users["admin@aivo.test"].role == Role.ADMIN
    elif_ = users["elif@kahveci.test"]
    assert (elif_.role, elif_.plan, elif_.status) == (Role.BUSINESS, Plan.FREE, UserStatus.ACTIVE)
    assert verify_password("DemoKahve2026", elif_.password_hash)
    assert report == [
        "oluşturuldu: admin@aivo.test (ADMIN)",
        "oluşturuldu: elif@kahveci.test (BUSINESS)",
    ]
    assert "DemoKahve2026" not in " ".join(report)


@pytest.mark.req("BR-10")
def test_seed_is_repeatable_and_resets_demo_accounts(db: Session) -> None:
    clock = FakeClock(T0)
    seed_demo(db, clock, _demo())
    db.commit()
    elif_ = _users(db)["elif@kahveci.test"]
    elif_.failed_login_count = 5
    elif_.locked_until = T0 + timedelta(minutes=15)
    elif_.status = UserStatus.SUSPENDED
    db.commit()

    report = seed_demo(db, clock, _demo(business_password="YeniKahve2026"))
    db.commit()
    users = _users(db)
    assert len(users) == 2
    elif_ = users["elif@kahveci.test"]
    assert (elif_.failed_login_count, elif_.locked_until, elif_.status) == (
        0,
        None,
        UserStatus.ACTIVE,
    )
    assert verify_password("YeniKahve2026", elif_.password_hash)
    assert report[1] == "sıfırlandı: elif@kahveci.test (BUSINESS)"


@pytest.mark.req("BR-11")
def test_seed_rejects_weak_demo_password(db: Session) -> None:
    with pytest.raises(AppError):
        seed_demo(db, FakeClock(T0), _demo(admin_password="zayif"))


@pytest.mark.req("BR-11")
def test_seed_rejects_weak_password_for_existing_account(db: Session) -> None:
    seed_demo(db, FakeClock(T0), _demo())
    db.commit()
    with pytest.raises(AppError):
        seed_demo(db, FakeClock(T0), _demo(business_password="zayif"))


@pytest.mark.req("FR-01")
def test_demo_settings_read_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DEMO_ADMIN_EMAIL", "yonetici@aivo.test")
    monkeypatch.setenv("DEMO_ADMIN_PASSWORD", "OrtamParola1")
    monkeypatch.setenv("DEMO_BUSINESS_EMAIL", "kafe@aivo.test")
    monkeypatch.setenv("DEMO_BUSINESS_PASSWORD", "OrtamParola2")
    demo = DemoSettings(_env_file=None)  # type: ignore[call-arg]
    assert demo.admin_email == "yonetici@aivo.test"
    assert demo.business_password.get_secret_value() == "OrtamParola2"
    assert "OrtamParola2" not in repr(demo)
