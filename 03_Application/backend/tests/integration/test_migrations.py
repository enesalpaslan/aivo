"""T1.2 — Alembic göçleri modellerle tutarlı ve uygulanabilir (NFR-06)."""

from pathlib import Path

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from sqlalchemy import inspect

import app.models  # noqa: F401  — tüm modelleri metadata'ya kaydeder
from app.db import Base, create_db_engine

BACKEND_DIR = Path(__file__).resolve().parents[2]


def _alembic_config(url: str) -> Config:
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    return cfg


@pytest.mark.req("NFR-06")
def test_upgrade_head_then_models_match_schema(tmp_path: Path) -> None:
    url = f"sqlite:///{tmp_path / 'm.db'}"
    command.upgrade(_alembic_config(url), "head")
    engine = create_db_engine(url)
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
        assert "alembic_version" in inspect(conn).get_table_names()
    engine.dispose()
    assert diff == [], f"Modeller ile göçler uyumsuz; yeni göç üretin: {diff}"


@pytest.mark.req("NFR-06")
def test_downgrade_to_base_and_upgrade_again(tmp_path: Path) -> None:
    cfg = _alembic_config(f"sqlite:///{tmp_path / 'm.db'}")
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
