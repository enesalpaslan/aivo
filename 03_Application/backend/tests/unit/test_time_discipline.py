"""C-06 — İş mantığında sistem saati doğrudan okunmaz; yalnızca app/clock.py okur."""

import re
from pathlib import Path

import pytest

APP_DIR = Path(__file__).resolve().parents[2] / "app"
FORBIDDEN = re.compile(r"datetime\.now\(|datetime\.utcnow\(|date\.today\(|time\.time\(")
ALLOWED = {APP_DIR / "clock.py"}


@pytest.mark.req("C-06")
def test_no_direct_system_time_calls_outside_clock() -> None:
    offenders = [
        f"{path.relative_to(APP_DIR.parent)}:{n}"
        for path in sorted(APP_DIR.rglob("*.py"))
        if path not in ALLOWED
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if FORBIDDEN.search(line)
    ]
    assert offenders == [], f"Clock kullanın (C-06): {offenders}"
