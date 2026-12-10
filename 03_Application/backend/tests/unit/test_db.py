"""T1.2 — Veritabanı altyapısı (C-04, NFR-06)."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest
from sqlalchemy import Engine, ForeignKey, String, select, text
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from app import db as db_module
from app.db import Base, UtcDateTime, create_db_engine, make_session_factory, session_scope

ISTANBUL = timezone(timedelta(hours=3))


class _TestBase(DeclarativeBase):
    """Uygulama metadata'sını kirletmemek için yalnızca testte kullanılan taban."""

    type_annotation_map = Base.type_annotation_map


class _Parent(_TestBase):
    __tablename__ = "parent"
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime]


class _Child(_TestBase):
    __tablename__ = "child"
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("parent.id"))
    note: Mapped[str] = mapped_column(String(10))


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[Engine]:
    eng = create_db_engine(f"sqlite:///{tmp_path / 'test.db'}")
    _TestBase.metadata.create_all(eng)
    yield eng
    eng.dispose()


# --- Zaman sütunları (C-04) ------------------------------------------------


@pytest.mark.req("C-04")
def test_datetime_columns_use_utc_type() -> None:
    assert isinstance(_Parent.__table__.c.at.type, UtcDateTime)


@pytest.mark.req("C-04")
def test_aware_datetime_is_stored_as_utc_and_read_back_aware(engine: Engine) -> None:
    local = datetime(2026, 12, 31, 23, 30, tzinfo=ISTANBUL)  # İstanbul 23:30 = 20:30 UTC
    with Session(engine) as s:
        s.add(_Parent(id=1, at=local))
        s.commit()
    with Session(engine) as s:
        raw = s.execute(text("SELECT at FROM parent")).scalar_one()
        loaded = s.get(_Parent, 1)
        assert loaded is not None
        assert loaded.at == local
        assert loaded.at.tzinfo == UTC
        assert loaded.at.hour == 20
    assert "20:30" in str(raw)


@pytest.mark.req("C-04")
def test_naive_datetime_is_rejected(engine: Engine) -> None:
    with Session(engine) as s:
        s.add(_Parent(id=1, at=datetime(2026, 1, 1, 12, 0)))  # noqa: DTZ001
        with pytest.raises(StatementError, match="timezone"):
            s.commit()


@pytest.mark.req("C-04")
def test_null_datetime_passes_through() -> None:
    t = UtcDateTime()
    assert t.process_bind_param(None, None) is None  # type: ignore[arg-type]
    assert t.process_result_value(None, None) is None  # type: ignore[arg-type]


@pytest.mark.req("C-04")
def test_utc_ordering_is_preserved_across_offsets(engine: Engine) -> None:
    early = datetime(2026, 3, 1, 10, 0, tzinfo=ISTANBUL)  # 07:00 UTC
    late = datetime(2026, 3, 1, 8, 0, tzinfo=UTC)  # 08:00 UTC
    with Session(engine) as s:
        s.add_all([_Parent(id=1, at=late), _Parent(id=2, at=early)])
        s.commit()
        ids = s.scalars(select(_Parent.id).order_by(_Parent.at)).all()
    assert ids == [2, 1]


# --- SQLite ayarları -------------------------------------------------------


@pytest.mark.req("NFR-06")
def test_file_database_uses_wal_and_foreign_keys(engine: Engine) -> None:
    with engine.connect() as c:
        assert c.execute(text("PRAGMA journal_mode")).scalar_one() == "wal"
        assert c.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
        assert c.execute(text("PRAGMA busy_timeout")).scalar_one() >= 5000


@pytest.mark.req("NFR-06")
def test_foreign_key_violation_is_rejected(engine: Engine) -> None:
    with Session(engine) as s:
        s.add(_Child(id=1, parent_id=999, note="yetim"))
        with pytest.raises(IntegrityError):
            s.commit()


@pytest.mark.req("NFR-06")
def test_memory_database_is_shared_between_connections() -> None:
    eng = create_db_engine("sqlite:///:memory:")
    _TestBase.metadata.create_all(eng)
    with Session(eng) as s:
        s.add(_Parent(id=1, at=datetime(2026, 1, 1, tzinfo=UTC)))
        s.commit()
    with Session(eng) as s:
        assert s.get(_Parent, 1) is not None
    with eng.connect() as c:
        assert c.execute(text("PRAGMA foreign_keys")).scalar_one() == 1
    eng.dispose()


@pytest.mark.req("NFR-06")
def test_non_sqlite_url_gets_no_sqlite_pragmas(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, dict[str, object]]] = []
    monkeypatch.setattr(
        db_module, "create_engine", lambda url, **kw: calls.append((url, kw)) or "engine"
    )
    assert create_db_engine("postgresql://u@localhost/aivo") == "engine"
    assert calls == [("postgresql://u@localhost/aivo", {"pool_pre_ping": True})]


# --- Oturum yaşam döngüsü -------------------------------------------------


@pytest.mark.req("NFR-06")
def test_session_scope_commits_on_success(engine: Engine) -> None:
    factory = make_session_factory(engine)
    with session_scope(factory) as s:
        s.add(_Parent(id=1, at=datetime(2026, 1, 1, tzinfo=UTC)))
    with factory() as s:
        assert s.get(_Parent, 1) is not None


@pytest.mark.req("NFR-06")
def test_session_scope_rolls_back_on_error(engine: Engine) -> None:
    factory = make_session_factory(engine)
    with pytest.raises(RuntimeError), session_scope(factory) as s:
        s.add(_Parent(id=1, at=datetime(2026, 1, 1, tzinfo=UTC)))
        s.flush()
        raise RuntimeError("iş kuralı hatası")
    with factory() as s:
        assert s.get(_Parent, 1) is None


@pytest.mark.req("NFR-06")
def test_objects_stay_usable_after_commit(engine: Engine) -> None:
    factory = make_session_factory(engine)
    with session_scope(factory) as s:
        p = _Parent(id=1, at=datetime(2026, 1, 1, tzinfo=UTC))
        s.add(p)
    assert p.at.year == 2026  # expire_on_commit=False
