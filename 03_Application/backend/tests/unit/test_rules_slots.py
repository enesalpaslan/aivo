"""Slot hesaplama (BR-14, BR-16, C-04; T12.1). İstanbul = UTC+3 (DST yok)."""

import itertools
from datetime import UTC, date, datetime, timedelta

import pytest

from app.rules.slots import (
    PRODUCTION_LEAD,
    due_slots,
    first_production_slot,
    next_slot,
    production_time,
    slot_on,
    slots_in,
)

pytestmark = pytest.mark.req("BR-16")


def utc(y: int, mo: int, d: int, h: int = 0, mi: int = 0, s: int = 0) -> datetime:
    return datetime(y, mo, d, h, mi, s, tzinfo=UTC)


def ist(y: int, mo: int, d: int, h: int = 0, mi: int = 0) -> datetime:
    """İstanbul yerel saatini UTC'ye çevirir (UTC+3)."""
    return utc(y, mo, d, h, mi) - timedelta(hours=3)


@pytest.mark.req("C-04")
def test_slot_on_uses_istanbul_time() -> None:
    assert slot_on(date(2026, 12, 8), "18:00") == utc(2026, 12, 8, 15)
    # gece yarısından önceki İstanbul saati, UTC'de bir önceki güne düşer
    assert slot_on(date(2026, 12, 8), "01:30") == utc(2026, 12, 7, 22, 30)
    assert slot_on(date(2026, 12, 8), "00:00") == utc(2026, 12, 7, 21)
    assert slot_on(date(2026, 12, 8), "23:59") == utc(2026, 12, 8, 20, 59)


def test_production_time_is_24h_before() -> None:
    assert timedelta(hours=24) == PRODUCTION_LEAD
    assert production_time(ist(2026, 12, 8, 18)) == ist(2026, 12, 7, 18)


@pytest.mark.req("BR-14")
def test_slots_in_week_order_and_inclusive_bounds() -> None:
    # 07.12.2026 Pazartesi
    got = slots_in(["TUE", "FRI"], "18:00", ist(2026, 12, 7), ist(2026, 12, 14))
    assert got == [ist(2026, 12, 8, 18), ist(2026, 12, 11, 18)]
    # sınırlar dâhil
    assert slots_in(["TUE"], "18:00", ist(2026, 12, 8, 18), ist(2026, 12, 8, 18)) == [
        ist(2026, 12, 8, 18)
    ]
    assert slots_in(["TUE"], "18:00", ist(2026, 12, 8, 18, 1), ist(2026, 12, 15, 17, 59)) == []


@pytest.mark.req("BR-14")
def test_slots_in_week_rollover() -> None:
    """Hafta geçişi: Pazar → Pazartesi."""
    got = slots_in(["SUN", "MON"], "09:00", ist(2026, 12, 13), ist(2026, 12, 15))
    assert got == [ist(2026, 12, 13, 9), ist(2026, 12, 14, 9)]  # Paz 13, Pzt 14


@pytest.mark.req("C-04")
def test_slots_in_month_and_year_rollover() -> None:
    # 31.12.2026 Perşembe, 01.01.2027 Cuma
    got = slots_in(["THU", "FRI"], "00:30", ist(2026, 12, 30), ist(2027, 1, 2))
    assert got == [ist(2026, 12, 31, 0, 30), ist(2027, 1, 1, 0, 30)]
    assert got[1] == utc(2026, 12, 31, 21, 30)  # UTC'de hâlâ 2026
    # 28.02.2027 Pazar → 01.03.2027 Pazartesi
    got = slots_in(["SUN", "MON"], "23:00", ist(2027, 2, 27), ist(2027, 3, 2))
    assert got == [ist(2027, 2, 28, 23), ist(2027, 3, 1, 23)]


def test_slots_in_every_day_and_daylong_window() -> None:
    every = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
    got = slots_in(every, "12:00", ist(2026, 12, 1), ist(2026, 12, 31, 23, 59))
    assert len(got) == 31
    assert all(b - a == timedelta(days=1) for a, b in itertools.pairwise(got))


def test_next_slot_strictly_after() -> None:
    assert next_slot(["TUE", "FRI"], "18:00", ist(2026, 12, 8, 17, 59)) == ist(2026, 12, 8, 18)
    assert next_slot(["TUE", "FRI"], "18:00", ist(2026, 12, 8, 18)) == ist(2026, 12, 11, 18)
    # tek gün: bir sonraki hafta
    assert next_slot(["TUE"], "18:00", ist(2026, 12, 8, 18)) == ist(2026, 12, 15, 18)
    # yıl geçişi
    assert next_slot(["FRI"], "00:30", ist(2026, 12, 26)) == ist(2027, 1, 1, 0, 30)


class TestActivationBoundary:
    """BR-16: aktifleştirme üretim zamanından sonraysa o slot atlanır (K-51: eşit → üretilir)."""

    days, time = ["TUE"], "18:00"
    slot = ist(2026, 12, 15, 18)  # Salı
    production = ist(2026, 12, 14, 18)  # Pazartesi 18:00

    def test_activated_before_production(self) -> None:
        activated = self.production - timedelta(minutes=1)
        assert first_production_slot(self.days, self.time, activated) == self.slot

    def test_activated_exactly_at_production(self) -> None:
        assert first_production_slot(self.days, self.time, self.production) == self.slot

    def test_activated_one_second_after_production_skips_slot(self) -> None:
        activated = self.production + timedelta(seconds=1)
        assert first_production_slot(self.days, self.time, activated) == ist(2026, 12, 22, 18)

    def test_activated_between_production_and_slot_skips(self) -> None:
        activated = self.slot - timedelta(hours=1)
        assert first_production_slot(self.days, self.time, activated) == ist(2026, 12, 22, 18)


class TestDueSlots:
    days, time = ["TUE", "FRI"], "18:00"

    def test_due_when_production_time_reached(self) -> None:
        active = ist(2026, 12, 5, 9)  # Cuma 04.12 slotu geride kaldı
        # Salı 08.12 18:00'in üretim zamanı Pzt 07.12 18:00
        assert (
            due_slots(self.days, self.time, active_since=active, now=ist(2026, 12, 7, 17, 59)) == []
        )
        assert due_slots(self.days, self.time, active_since=active, now=ist(2026, 12, 7, 18)) == [
            ist(2026, 12, 8, 18)
        ]

    def test_production_before_activation_not_due(self) -> None:
        # 07.12 18:30'da aktifleştirildi: Salı 08.12 slotunun üretim zamanı geçmişti
        active = ist(2026, 12, 7, 18, 30)
        now = ist(2026, 12, 10, 18)  # Cuma 11.12 slotunun üretim zamanı
        assert due_slots(self.days, self.time, active_since=active, now=now) == [
            ist(2026, 12, 11, 18)
        ]

    def test_multiple_missed_slots_listed_in_order(self) -> None:
        """Sunucu bir süre kapalı kaldıysa geçmiş üretim zamanlı tüm slotlar sırayla döner."""
        active = ist(2026, 12, 7, 0)
        got = due_slots(self.days, self.time, active_since=active, now=ist(2026, 12, 14, 18))
        assert got == [ist(2026, 12, 8, 18), ist(2026, 12, 11, 18), ist(2026, 12, 15, 18)]
        assert all(production_time(s) <= ist(2026, 12, 14, 18) for s in got)
