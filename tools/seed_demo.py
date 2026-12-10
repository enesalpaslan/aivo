"""Demo verisini kurar (manuel testler ve sunum için).

    cd 03_Application/backend && uv run python ../../tools/seed_demo.py

Hesaplar ve parolalar `.env`'deki DEMO_* değişkenlerinden okunur (örnek değerler
`.env.example`'da). Tekrar çalıştırmak güvenlidir: hesaplar sıfırlanır.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "03_Application" / "backend"))

from app.clock import SystemClock
from app.config import get_settings
from app.db import create_db_engine, make_session_factory, session_scope
from app.errors import AppError
from app.seed import DEMO_BUSINESS_NAME, DemoSettings, seed_demo


def main() -> int:
    engine = create_db_engine(get_settings().database_url)
    try:
        with session_scope(make_session_factory(engine)) as session:
            report = seed_demo(session, SystemClock(), DemoSettings())
    except AppError:
        print("DEMO_* parolaları BR-11 kuralına uymuyor (8–64, büyük/küçük harf, rakam).")
        return 1
    finally:
        engine.dispose()
    print(f"Demo verisi hazır ({DEMO_BUSINESS_NAME}):")
    for line in report:
        print(f"  - {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
