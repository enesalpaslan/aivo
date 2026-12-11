"""SRS 2.6 referans test verisini kurar: 50 işletme, 1.000 proje, 100 seri, 2.000 planlı yayın.

    cd 03_Application/backend && uv run python ../../tools/seed_reference.py

Performans ve zamanlayıcı ölçümleri (T16.6–T16.8) için. Veri kurgusaldır; hesaplar
`isletme01@referans.test` … `isletme50@referans.test`, parolaları `.env`'deki
DEMO_BUSINESS_PASSWORD'dür. Referans verisi zaten varsa hiçbir şey değiştirmez.
"""

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "03_Application" / "backend"))

from app.clock import SystemClock
from app.config import get_settings
from app.db import create_db_engine, make_session_factory, session_scope
from app.reference_data import REFERENCE, seed_reference
from app.security import TokenCipher
from app.seed import DemoSettings


def main() -> int:
    settings = get_settings()
    password = DemoSettings().business_password.get_secret_value()
    engine = create_db_engine(settings.database_url)
    started = time.monotonic()
    try:
        with session_scope(make_session_factory(engine)) as session:
            report = seed_reference(
                session,
                SystemClock(),
                REFERENCE,
                password=password,
                cipher=TokenCipher.from_settings(settings),
            )
    finally:
        engine.dispose()
    print(f"Referans verisi ({time.monotonic() - started:.1f} sn):")
    for line in report:
        print(f"  - {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
