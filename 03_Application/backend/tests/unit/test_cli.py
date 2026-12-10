"""T2.1 — `python -m app.cli create-admin` (parola ekrana basılmaz)."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app import cli
from app.clock import FakeClock
from app.db import Base, create_db_engine, make_session_factory
from app.enums import Role
from app.models.user import User

PASSWORD = "GucluParola1"


@pytest.fixture
def factory(tmp_path: Path) -> Iterator[sessionmaker[Session]]:
    engine = create_db_engine(f"sqlite:///{tmp_path / 'cli.db'}")
    Base.metadata.create_all(engine)
    yield make_session_factory(engine)
    engine.dispose()


def _prompt(*answers: str):  # type: ignore[no-untyped-def]
    it = iter(answers)
    return lambda _label: next(it)


@pytest.mark.req("FR-03")
def test_create_admin_command_success(
    factory: sessionmaker[Session], capsys: pytest.CaptureFixture[str]
) -> None:
    code = cli.create_admin_command(
        "admin@aivo.test", factory, FakeClock(), prompt=_prompt(PASSWORD, PASSWORD)
    )
    out = capsys.readouterr()
    assert code == 0
    assert "oluşturuldu" in out.out
    assert PASSWORD not in out.out + out.err
    with factory() as s:
        assert s.scalars(select(User.role)).one() == Role.ADMIN


@pytest.mark.req("FR-03")
def test_create_admin_command_password_mismatch(
    factory: sessionmaker[Session], capsys: pytest.CaptureFixture[str]
) -> None:
    code = cli.create_admin_command(
        "admin@aivo.test", factory, FakeClock(), prompt=_prompt(PASSWORD, "Baska1Parola")
    )
    assert code == 1
    assert "eşleşmiyor" in capsys.readouterr().err
    with factory() as s:
        assert s.scalars(select(User)).first() is None


@pytest.mark.req("BR-11", "FR-01")
@pytest.mark.parametrize(
    ("email", "password", "message"),
    [
        ("admin@aivo.test", "zayif", "Parola"),
        ("gecersiz", PASSWORD, "E-posta"),
    ],
)
def test_create_admin_command_validation(
    factory: sessionmaker[Session],
    capsys: pytest.CaptureFixture[str],
    email: str,
    password: str,
    message: str,
) -> None:
    code = cli.create_admin_command(email, factory, FakeClock(), prompt=_prompt(password, password))
    assert code == 1
    assert message in capsys.readouterr().err


@pytest.mark.req("FR-01")
def test_create_admin_command_duplicate(
    factory: sessionmaker[Session], capsys: pytest.CaptureFixture[str]
) -> None:
    for _ in range(2):
        code = cli.create_admin_command(
            "admin@aivo.test", factory, FakeClock(), prompt=_prompt(PASSWORD, PASSWORD)
        )
    assert code == 1
    assert "zaten" in capsys.readouterr().err
