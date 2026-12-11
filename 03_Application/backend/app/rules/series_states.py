"""Seri durum makinesi ve aktifleştirme kuralları (Şekil 4, FR-16b, d; BR-14; K-47).

PAUSED →(aktifleştir)→ ACTIVE; ACTIVE →(kullanıcı/sistem duraklatır)→ PAUSED;
PAUSED/ACTIVE →(durdur)→ STOPPED. STOPPED son durumdur. Geçersiz geçiş SERIES_STATE_INVALID.
"""

from collections.abc import Iterable
from enum import StrEnum

from app.enums import Plan, SeriesStatus
from app.errors import AppError

ACTIVE_LIMIT = {Plan.FREE: 1, Plan.PRO: 5}  # BR-14
MIN_GAP_MINUTES = 60  # FR-16b


class SeriesEvent(StrEnum):
    ACTIVATE = "ACTIVATE"
    USER_PAUSE = "USER_PAUSE"
    SYSTEM_PAUSE = "SYSTEM_PAUSE"
    STOP = "STOP"


_TRANSITIONS: dict[tuple[SeriesStatus, SeriesEvent], SeriesStatus] = {
    (SeriesStatus.PAUSED, SeriesEvent.ACTIVATE): SeriesStatus.ACTIVE,
    (SeriesStatus.ACTIVE, SeriesEvent.USER_PAUSE): SeriesStatus.PAUSED,
    (SeriesStatus.ACTIVE, SeriesEvent.SYSTEM_PAUSE): SeriesStatus.PAUSED,
    (SeriesStatus.PAUSED, SeriesEvent.STOP): SeriesStatus.STOPPED,
    (SeriesStatus.ACTIVE, SeriesEvent.STOP): SeriesStatus.STOPPED,
}


def next_series_status(current: SeriesStatus, event: SeriesEvent) -> SeriesStatus:
    try:
        return _TRANSITIONS[(current, event)]
    except KeyError:
        raise AppError("SERIES_STATE_INVALID") from None


def minutes_of(hhmm: str) -> int:
    hours, minutes = hhmm.split(":")
    return int(hours) * 60 + int(minutes)


def time_conflict(days_a: Iterable[str], time_a: str, days_b: Iterable[str], time_b: str) -> bool:
    """FR-16b: ortak bir günde iki paylaşım saati arasında 60 dakikadan az fark var mı?

    Yalnızca aynı hafta günü karşılaştırılır; gece yarısını aşan fark (ör. Pzt 23:30 –
    Sal 00:10) çakışma sayılmaz (K-47).
    """
    if not set(days_a) & set(days_b):
        return False
    return abs(minutes_of(time_a) - minutes_of(time_b)) < MIN_GAP_MINUTES
