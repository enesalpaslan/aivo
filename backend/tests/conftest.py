import shutil
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import create_app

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


@pytest.fixture
def client() -> Iterator[TestClient]:
    with TestClient(create_app()) as c:
        yield c
