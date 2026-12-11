"""Seri slotları (BR-14, BR-16, C-04). Saf fonksiyonlar; tüm girdi/çıktı zamanları UTC'dir,
takvim (gün + SS:DD) Europe/Istanbul'a göre yorumlanır.

- Slot: serinin bir paylaşım günü ve saatindeki tek paylaşım zamanı.
- Üretim zamanı: slot − 24 saat (BR-16).
- Seri, bir slotun üretim zamanı geçtikten sonra aktifleştirildiyse o slot atlanır; üretim
  zamanı aktifleştirme anına **eşitse** üretilir (K-51).
"""

from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta

from app.clock import ISTANBUL, to_istanbul
from app.enums import Weekday
from app.rules.series_states import minutes_of

PRODUCTION_LEAD = timedelta(hours=24)
_WEEKDAY_INDEX = {day.value: i for i, day in enumerate(Weekday)}  # MON=0 = date.weekday()


def slot_on(day: date, time: str) -> datetime:
    """Verilen İstanbul takvim gününde, `SS:DD` saatindeki slot (UTC)."""
    minutes = minutes_of(time)
    local = datetime(day.year, day.month, day.day, minutes // 60, minutes % 60, tzinfo=ISTANBUL)
    return local.astimezone(UTC)


def production_time(slot: datetime) -> datetime:
    return slot - PRODUCTION_LEAD


def slots_in(days: Iterable[str], time: str, start: datetime, end: datetime) -> list[datetime]:
    """`start <= slot <= end` olan slotlar, artan sırada."""
    indexes = {_WEEKDAY_INDEX[d] for d in days}
    found: list[datetime] = []
    day = to_istanbul(start).date() - timedelta(days=1)
    last = to_istanbul(end).date() + timedelta(days=1)
    while day <= last:
        if day.weekday() in indexes:
            slot = slot_on(day, time)
            if start <= slot <= end:
                found.append(slot)
        day += timedelta(days=1)
    return found


def next_slot(days: Iterable[str], time: str, after: datetime) -> datetime:
    """`after`'dan **sonraki** ilk slot (en geç 8 gün içinde; takvimde en az 1 gün var)."""
    later = [s for s in slots_in(days, time, after, after + timedelta(days=8)) if s > after]
    return later[0]


def due_slots(
    days: Iterable[str], time: str, *, active_since: datetime, now: datetime
) -> list[datetime]:
    """Üretim zamanı `[active_since, now]` aralığına düşen slotlar (BR-16)."""
    return slots_in(days, time, active_since + PRODUCTION_LEAD, now + PRODUCTION_LEAD)


def first_production_slot(days: Iterable[str], time: str, activated_at: datetime) -> datetime:
    """Aktifleştirmeden sonra üretimi yapılacak ilk slot (BR-16)."""
    return next_slot(days, time, activated_at + PRODUCTION_LEAD - timedelta(microseconds=1))
