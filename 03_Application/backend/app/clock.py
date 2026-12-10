"""Saat soyutlaması ve saat dilimi yardımcıları (C-04, C-06, C-07).

İş mantığı `datetime.now()` çağırmaz; `Clock.now()` kullanır. Üretimde
`SystemClock`, testlerde ve test modunda (`TEST_MODE=true`) ileri alınabilen
`FakeClock` verilir. Tüm `now()` değerleri UTC ve timezone-aware'dir.
"""

import threading
from datetime import UTC, datetime, timedelta
from typing import Protocol
from zoneinfo import ZoneInfo

from fastapi import Request

ISTANBUL = ZoneInfo("Europe/Istanbul")


def _require_aware(value: datetime) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("Zaman değeri timezone bilgisi içermeli (C-04).")


class Clock(Protocol):
    def now(self) -> datetime:
        """Şu anki zaman (UTC, timezone-aware)."""
        ...


class SystemClock:
    def now(self) -> datetime:
        return datetime.now(UTC)


class FakeClock:
    """Elle ayarlanan, yalnızca ileri alınabilen saat (testler ve test modu)."""

    def __init__(self, start: datetime | None = None) -> None:
        if start is None:
            start = datetime.now(UTC)
        _require_aware(start)
        self._now = start.astimezone(UTC)
        self._lock = threading.Lock()

    def now(self) -> datetime:
        with self._lock:
            return self._now

    def set(self, value: datetime) -> None:
        _require_aware(value)
        with self._lock:
            self._now = value.astimezone(UTC)

    def advance(self, delta: timedelta) -> None:
        if delta < timedelta(0):
            raise ValueError("Saat geri alınamaz.")
        with self._lock:
            self._now += delta


def to_istanbul(value: datetime) -> datetime:
    """UTC (veya herhangi bir ofsetli) zamanı Europe/Istanbul'a çevirir."""
    _require_aware(value)
    return value.astimezone(ISTANBUL)


def month_start_utc(now: datetime) -> datetime:
    """`now`'ın içinde bulunduğu İstanbul takvim ayının başlangıcı, UTC olarak (BR-03)."""
    local = to_istanbul(now)
    start = local.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return start.astimezone(UTC)


def next_month_start_utc(now: datetime) -> datetime:
    """Bir sonraki İstanbul takvim ayının başlangıcı, UTC olarak."""
    local = to_istanbul(now)
    year, month = (local.year + 1, 1) if local.month == 12 else (local.year, local.month + 1)
    return datetime(year, month, 1, tzinfo=ISTANBUL).astimezone(UTC)


def is_minute_precision(value: datetime) -> bool:
    """Saniye ve mikrosaniye bileşeni 0 mı (FR-10a: dakika hassasiyeti)."""
    return value.second == 0 and value.microsecond == 0


def get_clock(request: Request) -> Clock:
    """FastAPI bağımlılığı: uygulamanın saati."""
    clock: Clock = request.app.state.clock
    return clock
