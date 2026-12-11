"""Konu kuyruğu kuralları (BR-15, BR-01; saf fonksiyonlar, K-48).

Tekrar: aynı seride QUEUED veya IN_PROGRESS bir konu ya da son 30 gün içinde (yayın
zamanından itibaren 30 × 24 saat dâhil) PUBLISHED olmuş bir konu; karşılaştırma kırpılmış ve
büyük/küçük harf duyarsız (Türkçe kurallı: İ→i, I→ı) yapılır.
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.enums import TopicStatus
from app.rules.text import tr_casefold

QUEUE_MAX = 100  # kuyruktaki (QUEUED) konu sayısı üst sınırı
DUPLICATE_WINDOW = timedelta(days=30)


def topic_key(text: str) -> str:
    return tr_casefold(text.strip())


@dataclass(frozen=True)
class TopicFact:
    text: str
    status: TopicStatus
    published_at: datetime | None


def is_duplicate(text: str, existing: Iterable[TopicFact], now: datetime) -> bool:
    key = topic_key(text)
    for topic in existing:
        if topic_key(topic.text) != key:
            continue
        if topic.status in (TopicStatus.QUEUED, TopicStatus.IN_PROGRESS):
            return True
        if (
            topic.status is TopicStatus.PUBLISHED
            and topic.published_at is not None
            and now - topic.published_at <= DUPLICATE_WINDOW
        ):
            return True
    return False
