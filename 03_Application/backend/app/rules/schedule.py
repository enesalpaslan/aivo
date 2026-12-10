"""Yayın zamanı kuralları (FR-10a, BR-05, BR-06; FR-11b'de de kullanılır)."""

from collections.abc import Iterable
from datetime import datetime, timedelta

MIN_LEAD = timedelta(minutes=15)  # BR-05
MAX_LEAD = timedelta(minutes=43_200)  # BR-05: 30 gün
MIN_GAP = timedelta(minutes=60)  # BR-06 (tam 60 dk kabul)


def is_whole_minute(at: datetime) -> bool:
    """FR-10a: dakika hassasiyeti, saniye bileşeni 0; saat dilimi zorunlu."""
    return at.tzinfo is not None and at.second == 0 and at.microsecond == 0


def in_window(now: datetime, at: datetime) -> bool:
    """BR-05: now + 15 dk ≤ at ≤ now + 43.200 dk (iki sınır da dâhil)."""
    return now + MIN_LEAD <= at <= now + MAX_LEAD


def conflicts(at: datetime, others: Iterable[datetime]) -> bool:
    """BR-06: aynı hesaptaki başka bir yayınla arada 60 dakikadan az fark var mı?"""
    return any(abs(at - other) < MIN_GAP for other in others)
