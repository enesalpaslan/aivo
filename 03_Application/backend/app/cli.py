"""Yönetim komutları.

    uv run python -m app.cli create-admin --email admin@aivo.test

Parola iki kez sorulur ve ekrana basılmaz (SRS 2.3: ADMIN kurulumda komutla oluşturulur).
"""

import argparse
import getpass
import sys
from collections.abc import Callable

from sqlalchemy.orm import Session, sessionmaker

from app.clock import Clock, SystemClock
from app.config import get_settings
from app.db import create_db_engine, make_session_factory, session_scope
from app.errors import AppError
from app.services.users import create_admin

_FIELD_LABELS = {"email": "E-posta", "password": "Parola"}
_FIELD_HINTS = {
    "email": "geçerli biçimde olmalı (yerel@alan.uzantı, en fazla 254 karakter).",
    "password": "8–64 karakter olmalı; büyük harf, küçük harf ve rakam içermeli.",
}


def create_admin_command(
    email: str,
    factory: sessionmaker[Session],
    clock: Clock,
    prompt: Callable[[str], str] = getpass.getpass,
) -> int:
    password = prompt("Parola: ")
    if prompt("Parola (tekrar): ") != password:
        print("Parolalar eşleşmiyor; yönetici oluşturulmadı.", file=sys.stderr)
        return 1
    try:
        with session_scope(factory) as session:
            user = create_admin(session, clock, email=email, password=password)
            created = user.email
    except AppError as err:
        if err.code == "EMAIL_ALREADY_EXISTS":
            print("Bu e-postayla bir hesap zaten var.", file=sys.stderr)
        for field in err.fields:
            if err.code == "VALIDATION_ERROR":
                print(f"{_FIELD_LABELS[field]} {_FIELD_HINTS[field]}", file=sys.stderr)
        return 1
    print(f"Yönetici oluşturuldu: {created}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.cli", description="AIVO yönetim komutları")
    sub = parser.add_subparsers(dest="command", required=True)
    admin = sub.add_parser("create-admin", help="Sistem yöneticisi (ADMIN) hesabı oluşturur")
    admin.add_argument("--email", required=True)
    args = parser.parse_args(argv)

    engine = create_db_engine(get_settings().database_url)
    try:
        return create_admin_command(args.email, make_session_factory(engine), SystemClock())
    finally:
        engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
