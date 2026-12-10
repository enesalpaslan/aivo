"""T1.3 — Saat soyutlaması ve saat dilimi yardımcıları (C-04, C-06, C-07, BR-03)."""

import threading
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.clock import (
    ISTANBUL,
    FakeClock,
    SystemClock,
    is_minute_precision,
    month_start_utc,
    next_month_start_utc,
    to_istanbul,
)
from app.main import create_app
from tests.conftest import make_settings


def utc(*args: int) -> datetime:
    return datetime(*args, tzinfo=UTC)  # type: ignore[misc]


# --- SystemClock / FakeClock ----------------------------------------------


@pytest.mark.req("C-06")
def test_system_clock_returns_aware_utc_now() -> None:
    before = datetime.now(UTC)
    now = SystemClock().now()
    assert now.tzinfo == UTC
    assert before <= now <= datetime.now(UTC)


@pytest.mark.req("C-06")
def test_fake_clock_is_frozen_until_changed() -> None:
    clock = FakeClock(utc(2026, 5, 1, 12, 0))
    assert clock.now() == clock.now() == utc(2026, 5, 1, 12, 0)


@pytest.mark.req("C-06")
def test_fake_clock_advance_and_set() -> None:
    clock = FakeClock(utc(2026, 5, 1, 12, 0))
    clock.advance(timedelta(hours=25, minutes=1))
    assert clock.now() == utc(2026, 5, 2, 13, 1)
    clock.set(utc(2027, 1, 1))
    assert clock.now() == utc(2027, 1, 1)


@pytest.mark.req("C-06")
def test_fake_clock_normalises_to_utc() -> None:
    clock = FakeClock(datetime(2026, 5, 1, 15, 0, tzinfo=ISTANBUL))
    assert clock.now() == utc(2026, 5, 1, 12, 0)
    assert clock.now().tzinfo == UTC


@pytest.mark.req("C-06")
def test_fake_clock_defaults_to_current_time() -> None:
    assert abs(FakeClock().now() - datetime.now(UTC)) < timedelta(seconds=5)


@pytest.mark.req("C-06")
@pytest.mark.parametrize("bad", [timedelta(seconds=-1), timedelta(days=-3)])
def test_fake_clock_cannot_go_backwards(bad: timedelta) -> None:
    clock = FakeClock(utc(2026, 5, 1))
    with pytest.raises(ValueError, match="geri"):
        clock.advance(bad)
    assert clock.now() == utc(2026, 5, 1)


@pytest.mark.req("C-04")
def test_fake_clock_rejects_naive_datetime() -> None:
    with pytest.raises(ValueError, match="timezone"):
        FakeClock(datetime(2026, 1, 1))  # noqa: DTZ001
    with pytest.raises(ValueError, match="timezone"):
        FakeClock(utc(2026, 1, 1)).set(datetime(2026, 1, 1))  # noqa: DTZ001


@pytest.mark.req("C-06")
def test_fake_clock_advance_is_thread_safe() -> None:
    clock = FakeClock(utc(2026, 1, 1))

    def worker() -> None:
        for _ in range(500):
            clock.advance(timedelta(seconds=1))

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert clock.now() == utc(2026, 1, 1) + timedelta(seconds=2000)


# --- İstanbul saati (C-04) -----------------------------------------------


@pytest.mark.req("C-04")
def test_to_istanbul_is_utc_plus_three() -> None:
    local = to_istanbul(utc(2026, 7, 1, 21, 30))
    assert (local.year, local.month, local.day, local.hour, local.minute) == (2026, 7, 2, 0, 30)
    assert local.utcoffset() == timedelta(hours=3)


@pytest.mark.req("C-04")
def test_to_istanbul_rejects_naive() -> None:
    with pytest.raises(ValueError, match="timezone"):
        to_istanbul(datetime(2026, 1, 1))  # noqa: DTZ001


# --- Takvim ayı (BR-03) — sınır değerler -----------------------------------


@pytest.mark.req("BR-03", "C-04")
@pytest.mark.parametrize(
    ("now", "expected_start"),
    [
        # Ayın ilk anı (İstanbul 1 Şubat 00:00 = 31 Ocak 21:00 UTC)
        (utc(2026, 1, 31, 21, 0), utc(2026, 1, 31, 21, 0)),
        # Ay başından bir dakika önce → hâlâ Ocak
        (utc(2026, 1, 31, 20, 59), utc(2025, 12, 31, 21, 0)),
        # UTC'de hâlâ 31 Ocak ama İstanbul'da 1 Şubat 02:00
        (utc(2026, 1, 31, 23, 0), utc(2026, 1, 31, 21, 0)),
        # Ay ortası
        (utc(2026, 2, 15, 9, 0), utc(2026, 1, 31, 21, 0)),
        # Ayın son anı (İstanbul 28 Şubat 23:59:59)
        (utc(2026, 2, 28, 20, 59, 59), utc(2026, 1, 31, 21, 0)),
        # Yıl sınırı: İstanbul 1 Ocak 2027 00:30
        (utc(2026, 12, 31, 21, 30), utc(2026, 12, 31, 21, 0)),
        # Yıl sınırından hemen önce: İstanbul 31 Aralık 23:59
        (utc(2026, 12, 31, 20, 59), utc(2026, 11, 30, 21, 0)),
        # Artık yıl şubatı
        (utc(2028, 2, 29, 12, 0), utc(2028, 1, 31, 21, 0)),
    ],
)
def test_month_start_utc_uses_istanbul_calendar(now: datetime, expected_start: datetime) -> None:
    assert month_start_utc(now) == expected_start
    assert month_start_utc(now).tzinfo == UTC


@pytest.mark.req("BR-03", "C-04")
@pytest.mark.parametrize(
    ("now", "expected_next"),
    [
        (utc(2026, 2, 15, 9, 0), utc(2026, 2, 28, 21, 0)),
        (utc(2026, 12, 31, 20, 59), utc(2026, 12, 31, 21, 0)),
        (utc(2026, 12, 31, 21, 0), utc(2027, 1, 31, 21, 0)),
    ],
)
def test_next_month_start_utc(now: datetime, expected_next: datetime) -> None:
    assert next_month_start_utc(now) == expected_next


@pytest.mark.req("BR-03")
def test_month_start_accepts_any_offset() -> None:
    other = datetime(2026, 3, 1, 0, 30, tzinfo=timezone(timedelta(hours=5)))  # 28 Şubat 19:30 UTC
    assert month_start_utc(other) == utc(2026, 1, 31, 21, 0)


# --- Dakika hassasiyeti (FR-10a) ------------------------------------------


@pytest.mark.req("FR-10")
@pytest.mark.parametrize(
    ("value", "ok"),
    [
        (utc(2026, 5, 1, 12, 0, 0), True),
        (utc(2026, 5, 1, 12, 0, 1), False),
        (datetime(2026, 5, 1, 12, 0, 0, 1, tzinfo=UTC), False),
        (utc(2026, 5, 1, 12, 59, 59), False),
    ],
)
def test_is_minute_precision(value: datetime, ok: bool) -> None:
    assert is_minute_precision(value) is ok


# --- Uygulamaya bağlama (C-07) --------------------------------------------


@pytest.mark.req("C-07")
def test_app_uses_system_clock_by_default(tmp_path: Path) -> None:
    app = create_app(make_settings(tmp_path))
    assert isinstance(app.state.clock, SystemClock)


@pytest.mark.req("C-07")
def test_app_uses_fake_clock_in_test_mode(tmp_path: Path) -> None:
    app = create_app(make_settings(tmp_path, test_mode=True))
    assert isinstance(app.state.clock, FakeClock)


@pytest.mark.req("C-06")
def test_get_clock_dependency_returns_app_clock(client: TestClient) -> None:
    from typing import Annotated

    from fastapi import Depends

    from app.clock import Clock, get_clock

    fake = FakeClock(utc(2026, 6, 1, 9, 0))
    client.app.state.clock = fake  # type: ignore[attr-defined]

    @client.app.get("/api/_t/now")  # type: ignore[attr-defined]
    def _now(clock: Annotated[Clock, Depends(get_clock)]) -> dict[str, str]:
        return {"now": clock.now().isoformat()}

    assert client.get("/api/_t/now").json() == {"now": "2026-06-01T09:00:00+00:00"}
