"""T2.3 — Giriş, çıkış, kilitleme (FR-02, BR-10). Tüm süreler FakeClock ile."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import FakeClock
from app.enums import Role, UserStatus
from app.errors import AppError
from app.models.auth_session import AuthSession
from app.models.user import User
from app.security import hash_password, hash_session_token
from app.services.auth import (
    LOCK_DURATION,
    MAX_FAILED_LOGINS,
    SESSION_TTL,
    login,
    logout,
    resolve_session,
)

T0 = datetime(2026, 6, 1, 9, 0, tzinfo=UTC)
EMAIL = "elif@kahveci.test"
PASSWORD = "GucluParola1"
WRONG = "YanlisParola1"


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(T0)


@pytest.fixture
def user(db: Session) -> User:
    u = User(
        email=EMAIL,
        password_hash=hash_password(PASSWORD, rounds=4),  # testte hızlı; doğrulama aynı
        role=Role.BUSINESS,
        created_at=T0,
    )
    db.add(u)
    db.commit()
    return u


def _code(db: Session, clock: FakeClock, password: str, email: str = EMAIL) -> str:
    with pytest.raises(AppError) as exc:
        login(db, clock, email=email, password=password)
    return exc.value.code


def _fail(db: Session, clock: FakeClock, times: int) -> list[str]:
    return [_code(db, clock, WRONG) for _ in range(times)]


@pytest.mark.req("FR-02")
def test_constants_match_srs() -> None:
    assert timedelta(minutes=60) == SESSION_TTL
    assert MAX_FAILED_LOGINS == 5
    assert timedelta(minutes=15) == LOCK_DURATION


@pytest.mark.req("FR-02")
def test_login_success_creates_60_minute_session(db: Session, clock: FakeClock, user: User) -> None:
    result = login(db, clock, email="ELIF@kahveci.test", password=PASSWORD)
    assert result.user.id == user.id
    assert result.expires_at == T0 + timedelta(minutes=60)
    stored = db.scalars(select(AuthSession)).one()
    assert stored.token_hash == hash_session_token(result.token)
    assert result.token not in stored.token_hash  # belirtecin kendisi saklanmaz
    assert stored.user_id == user.id


@pytest.mark.req("FR-02")
def test_unknown_email_and_wrong_password_look_the_same(
    db: Session, clock: FakeClock, user: User
) -> None:
    assert _code(db, clock, PASSWORD, email="yok@kahveci.test") == "INVALID_CREDENTIALS"
    assert _code(db, clock, WRONG) == "INVALID_CREDENTIALS"


@pytest.mark.req("BR-10")
def test_unknown_email_never_locks(db: Session, clock: FakeClock) -> None:
    codes = [_code(db, clock, WRONG, email="yok@kahveci.test") for _ in range(7)]
    assert set(codes) == {"INVALID_CREDENTIALS"}


@pytest.mark.req("BR-10")
def test_fourth_failure_does_not_lock(db: Session, clock: FakeClock, user: User) -> None:
    assert _fail(db, clock, 4) == ["INVALID_CREDENTIALS"] * 4
    db.refresh(user)
    assert user.failed_login_count == 4
    assert user.locked_until is None
    assert login(db, clock, email=EMAIL, password=PASSWORD).user.id == user.id


@pytest.mark.req("BR-10")
def test_fifth_failure_locks_for_15_minutes(db: Session, clock: FakeClock, user: User) -> None:
    assert _fail(db, clock, 5) == ["INVALID_CREDENTIALS"] * 4 + ["ACCOUNT_LOCKED"]
    db.refresh(user)
    assert user.locked_until == T0 + timedelta(minutes=15)


@pytest.mark.req("BR-10")
def test_correct_password_rejected_while_locked_and_lock_not_extended(
    db: Session, clock: FakeClock, user: User
) -> None:
    _fail(db, clock, 5)
    clock.advance(timedelta(minutes=14, seconds=59))
    assert _code(db, clock, PASSWORD) == "ACCOUNT_LOCKED"
    assert _code(db, clock, WRONG) == "ACCOUNT_LOCKED"
    db.refresh(user)
    assert user.locked_until == T0 + timedelta(minutes=15)  # uzamadı


@pytest.mark.req("BR-10")
def test_lock_ends_at_15_minutes_and_success_resets_counter(
    db: Session, clock: FakeClock, user: User
) -> None:
    _fail(db, clock, 5)
    clock.advance(timedelta(minutes=15))
    login(db, clock, email=EMAIL, password=PASSWORD)
    db.refresh(user)
    assert (user.failed_login_count, user.locked_until) == (0, None)


@pytest.mark.req("BR-10")
def test_lock_expiry_resets_counter_before_new_failure(
    db: Session, clock: FakeClock, user: User
) -> None:
    _fail(db, clock, 5)
    clock.advance(timedelta(minutes=15))
    assert _code(db, clock, WRONG) == "INVALID_CREDENTIALS"  # tekrar kilitlenmez
    db.refresh(user)
    assert (user.failed_login_count, user.locked_until) == (1, None)


@pytest.mark.req("BR-10")
def test_success_resets_counter_so_failures_must_be_consecutive(
    db: Session, clock: FakeClock, user: User
) -> None:
    _fail(db, clock, 4)
    login(db, clock, email=EMAIL, password=PASSWORD)
    assert _fail(db, clock, 4) == ["INVALID_CREDENTIALS"] * 4


@pytest.mark.req("FR-02")
def test_suspended_user_with_correct_password(db: Session, clock: FakeClock, user: User) -> None:
    user.status = UserStatus.SUSPENDED
    db.commit()
    assert _code(db, clock, PASSWORD) == "ACCOUNT_SUSPENDED"
    assert _code(db, clock, WRONG) == "INVALID_CREDENTIALS"  # parola yanlışsa durum sızmaz
    assert db.scalars(select(AuthSession)).first() is None


@pytest.mark.req("FR-02")
def test_session_valid_until_59_minutes_and_invalid_at_60(
    db: Session, clock: FakeClock, user: User
) -> None:
    token = login(db, clock, email=EMAIL, password=PASSWORD).token
    clock.advance(timedelta(minutes=59, seconds=59))
    assert resolve_session(db, clock, token) is not None
    clock.advance(timedelta(seconds=1))
    assert resolve_session(db, clock, token) is None


@pytest.mark.req("FR-02")
def test_logout_revokes_only_that_session(db: Session, clock: FakeClock, user: User) -> None:
    first = login(db, clock, email=EMAIL, password=PASSWORD).token
    second = login(db, clock, email=EMAIL, password=PASSWORD).token
    current = resolve_session(db, clock, first)
    assert current is not None
    logout(db, clock, current)
    assert resolve_session(db, clock, first) is None
    assert resolve_session(db, clock, second) is not None


@pytest.mark.req("FR-02")
@pytest.mark.parametrize("token", ["", "uydurma-belirtec"])
def test_unknown_token_is_not_a_session(
    db: Session, clock: FakeClock, user: User, token: str
) -> None:
    assert resolve_session(db, clock, token) is None
