"""T11.3 — BR-15 tekrar kuralı (durum denklik sınıfları, 29/30/31. gün sınırı; K-48)."""

from datetime import UTC, datetime, timedelta

import pytest

from app.enums import TopicStatus
from app.rules.topics import QUEUE_MAX, TopicFact, is_duplicate, topic_key

NOW = datetime(2027, 3, 1, 12, 0, tzinfo=UTC)
TEXT = "V60 ile filtre kahve nasıl demlenir"
pytestmark = pytest.mark.req("BR-15")


def test_queue_max() -> None:
    assert QUEUE_MAX == 100


def test_key_is_trimmed_and_case_insensitive() -> None:
    """AC-14.2: baştaki/sondaki boşluk ve harf farkı aynı konu sayılır (Türkçe İ/ı dâhil)."""
    assert topic_key(" v60 ile filtre kahve nasıl demlenir ") == topic_key(TEXT)
    assert topic_key("İZMİR KAHVESİ") == topic_key("izmir kahvesi")
    assert topic_key("ISPARTA") != topic_key("isparta")  # I → ı (Türkçe)


@pytest.mark.parametrize(
    ("status", "dup"),
    [
        (TopicStatus.QUEUED, True),
        (TopicStatus.IN_PROGRESS, True),
        (TopicStatus.REMOVED, False),
    ],
)
def test_status_classes(status: TopicStatus, dup: bool) -> None:
    existing = [TopicFact(TEXT, status, None)]
    assert is_duplicate("v60 ile filtre kahve nasıl demlenir ", existing, NOW) is dup


@pytest.mark.parametrize(
    ("age", "dup"),
    [
        (timedelta(days=29), True),
        (timedelta(days=30) - timedelta(seconds=1), True),
        (timedelta(days=30), True),  # 30. gün dâhil (K-48)
        (timedelta(days=30, seconds=1), False),
        (timedelta(days=31), False),
    ],
)
def test_published_within_30_days(age: timedelta, dup: bool) -> None:
    existing = [TopicFact(TEXT, TopicStatus.PUBLISHED, NOW - age)]
    assert is_duplicate(TEXT, existing, NOW) is dup


def test_different_text_is_not_duplicate() -> None:
    existing = [TopicFact(TEXT, TopicStatus.QUEUED, None)]
    assert is_duplicate("V60 ile soğuk demleme", existing, NOW) is False


def test_published_without_time_is_not_duplicate() -> None:
    assert is_duplicate(TEXT, [TopicFact(TEXT, TopicStatus.PUBLISHED, None)], NOW) is False
