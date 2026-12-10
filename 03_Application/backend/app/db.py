"""Veritabanı altyapısı: engine, oturum, model tabanı (T1.2).

- Tüm zaman sütunları `UtcDateTime`: yalnızca timezone-aware değer kabul eder,
  UTC olarak saklar ve UTC olarak geri verir (C-04).
- SQLite'ta WAL günlüğü, yabancı anahtar denetimi ve meşgul bekleme süresi açılır;
  böylece worker ile HTTP istekleri aynı dosyayı güvenle paylaşır (NFR-06).
- HTTP katmanı oturumu `get_db` ile alır (istek başına bir oturum); arka plan işleri
  `session_scope` kullanır.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any, ClassVar

from fastapi import Request
from sqlalchemy import DateTime, Engine, MetaData, create_engine, event
from sqlalchemy.engine import Dialect
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy.types import TypeDecorator

SQLITE_BUSY_TIMEOUT_MS = 5000

# Alembic'in kısıtlara kararlı adlar verebilmesi için adlandırma şablonu.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class UtcDateTime(TypeDecorator[datetime]):
    """Timezone-aware datetime; DB'de UTC saklanır (C-04). Naive değer reddedilir."""

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Zaman değeri timezone bilgisi içermeli (C-04).")
        return value.astimezone(UTC)

    def process_result_value(self, value: datetime | None, dialect: Dialect) -> datetime | None:
        if value is None:
            return None
        # SQLite ofset saklamaz; değer her zaman UTC yazıldığı için UTC olarak işaretlenir.
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class Base(DeclarativeBase):
    """Tüm modellerin tabanı."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    type_annotation_map: ClassVar[dict[Any, Any]] = {datetime: UtcDateTime()}


def _set_sqlite_pragmas(dbapi_conn: Any, _record: Any, *, wal: bool) -> None:
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA foreign_keys=ON")
    cur.execute(f"PRAGMA busy_timeout={SQLITE_BUSY_TIMEOUT_MS}")
    if wal:
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA synchronous=NORMAL")
    cur.close()


def create_db_engine(url: str) -> Engine:
    """URL'ye uygun engine; SQLite için güvenli varsayılanlar."""
    if not url.startswith("sqlite"):
        return create_engine(url, pool_pre_ping=True)

    in_memory = ":memory:" in url or url in ("sqlite://", "sqlite:///")
    kwargs: dict[str, Any] = {"connect_args": {"check_same_thread": False}}
    if in_memory:
        # Tek bağlantı paylaşılır; aksi hâlde her bağlantı boş bir DB görür.
        kwargs["poolclass"] = StaticPool
    engine = create_engine(url, **kwargs)
    wal = not in_memory

    @event.listens_for(engine, "connect")
    def _on_connect(dbapi_conn: Any, record: Any) -> None:
        _set_sqlite_pragmas(dbapi_conn, record, wal=wal)

    return engine


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, expire_on_commit=False)


@contextmanager
def session_scope(factory: sessionmaker[Session]) -> Iterator[Session]:
    """Başarıda commit, hatada rollback; her durumda kapatır (arka plan işleri için)."""
    session = factory()
    try:
        yield session
        session.commit()
    except BaseException:
        session.rollback()
        raise
    finally:
        session.close()


def get_db(request: Request) -> Iterator[Session]:
    """FastAPI bağımlılığı: istek başına bir oturum."""
    factory: sessionmaker[Session] = request.app.state.session_factory
    with session_scope(factory) as session:
        yield session
