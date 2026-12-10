import base64
import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine
from sqlalchemy.orm import Session

import app.models  # noqa: F401  — tüm tabloları metadata'ya kaydeder
from app.adapters.faults import FaultInjector
from app.config import Settings
from app.db import Base, create_db_engine, make_session_factory
from app.main import create_app

# Yalnızca testlerde kullanılan sahte anahtarlar (gizli değil).
TEST_SECRET_KEY = "test-oturum-anahtari-en-az-32-karakter"
TEST_ENCRYPTION_KEY = base64.b64encode(bytes(range(32))).decode()

FFMPEG_AVAILABLE = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None

_untagged: list[str] = []


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """`req` etiketi olmayan testleri raporla, ffmpeg yoksa ffmpeg testlerini atla."""
    skip_ffmpeg = pytest.mark.skip(reason="ffmpeg/ffprobe bulunamadı (TESTING.md §4)")
    for item in items:
        if item.get_closest_marker("req") is None:
            _untagged.append(item.nodeid)
        if item.get_closest_marker("ffmpeg") is not None and not FFMPEG_AVAILABLE:
            item.add_marker(skip_ffmpeg)


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter) -> None:
    if _untagged:
        terminalreporter.section("UYARI: req etiketi olmayan testler (TESTING.md §3)")
        for nodeid in _untagged:
            terminalreporter.write_line(f"  {nodeid}")
        terminalreporter.write_line(f"UNTAGGED_TESTS={len(_untagged)}")


def make_settings(tmp_path: Path, **overrides: object) -> Settings:
    """Kullanıcının .env dosyasından ve ortamdan bağımsız test yapılandırması."""
    values: dict[str, object] = {
        "_env_file": None,
        "secret_key": TEST_SECRET_KEY,
        "encryption_key": TEST_ENCRYPTION_KEY,
        "database_url": "sqlite:///:memory:",
        "media_dir": tmp_path / "media",
        "log_dir": tmp_path / "logs",
        "background_worker": False,  # testler işleri senkron çalıştırır
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return make_settings(tmp_path)


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    """Her test için bellek içi, şeması kurulmuş temiz veritabanıyla uygulama."""
    application = create_app(settings)
    Base.metadata.create_all(application.state.engine)
    with TestClient(application) as c:
        yield c


@pytest.fixture
def db_engine() -> Iterator[Engine]:
    """Her test için temiz, bellek içi veritabanı (şema kurulmuş)."""
    engine = create_db_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def db(db_engine: Engine) -> Iterator[Session]:
    """Servis testleri için oturum."""
    with make_session_factory(db_engine)() as session:
        yield session


@pytest.fixture(autouse=True)
def _isolate_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Geliştiricinin kabuğundaki AIVO ortam değişkenleri testleri etkilemesin."""
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)


@pytest.fixture
def faults() -> FaultInjector:
    """Temiz hata enjektörü; mock adaptör testlerinde `faults.set_text(...)` ile açılır."""
    return FaultInjector()
