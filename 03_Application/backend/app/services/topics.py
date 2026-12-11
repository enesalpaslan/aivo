"""Konu kuyruğu ve konu yaşam döngüsü — tek servis (FR-17a, BR-15, SRS 5.6; K-48).

Kuyruk = serinin QUEUED konuları, `position` küçükten büyüğe (baş = en küçük). Her işlemden
sonra QUEUED konuların sırası 0..n-1 olarak yeniden numaralanır. SRS 5.6 tablosunun her
satırı bu modülde bir fonksiyondur; seri çalıştırması (T12) ve yayın olayları bunları çağırır.
"""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.base import BrandContext, TopicSuggester
from app.adapters.guard import call_ai
from app.clock import Clock
from app.enums import SeriesStatus, TopicStatus
from app.errors import AppError
from app.models.series import Series, SeriesTopic
from app.rules.banned_words import find_violations
from app.rules.project import normalize_topic, valid_topic
from app.rules.topics import QUEUE_MAX, TopicFact, is_duplicate, topic_key


def queued(session: Session, series_id: int) -> list[SeriesTopic]:
    stmt = (
        select(SeriesTopic)
        .where(SeriesTopic.series_id == series_id, SeriesTopic.status == TopicStatus.QUEUED)
        .order_by(SeriesTopic.position, SeriesTopic.id)
    )
    return list(session.scalars(stmt).all())


def visible_topics(session: Session, series_id: int) -> list[SeriesTopic]:
    """Liste: önce IN_PROGRESS (üretimde), sonra kuyruk sırasıyla QUEUED (K-48)."""
    stmt = select(SeriesTopic).where(
        SeriesTopic.series_id == series_id, SeriesTopic.status == TopicStatus.IN_PROGRESS
    )
    return list(session.scalars(stmt.order_by(SeriesTopic.id)).all()) + queued(session, series_id)


def _renumber(topics: list[SeriesTopic]) -> None:
    for index, topic in enumerate(topics):
        topic.position = index


def _ensure_editable(series: Series) -> None:
    """SRS 5.6: STOPPED serinin kuyruğu değiştirilemez."""
    if series.status is SeriesStatus.STOPPED:
        raise AppError("SERIES_STATE_INVALID")


def get_topic(session: Session, series: Series, topic_id: int) -> SeriesTopic:
    topic = session.get(SeriesTopic, topic_id)
    if topic is None or topic.series_id != series.id:
        raise AppError("NOT_FOUND")
    return topic


def ensure_can_add(session: Session, series: Series, text: str, now: datetime) -> None:
    """BR-15: kuyruk dolu mu, konu tekrar mı? (AI önerisi ayıklaması da bunu kullanır)."""
    if len(queued(session, series.id)) >= QUEUE_MAX:
        raise AppError("QUEUE_FULL")
    if is_duplicate(text, facts(session, series.id), now):
        raise AppError("TOPIC_DUPLICATE")


def facts(session: Session, series_id: int) -> list[TopicFact]:
    rows = session.scalars(select(SeriesTopic).where(SeriesTopic.series_id == series_id)).all()
    return [TopicFact(t.text, t.status, t.published_at) for t in rows]


def add_topic(session: Session, clock: Clock, series: Series, text: object) -> SeriesTopic:
    """5.6 satır 1: kullanıcı ekler → QUEUED (kuyruğun sonuna)."""
    _ensure_editable(series)
    if not valid_topic(text):
        raise AppError("VALIDATION_ERROR", fields={"text": "VALIDATION_ERROR"})
    clean = normalize_topic(text)
    now = clock.now()
    ensure_can_add(session, series, clean, now)
    current = queued(session, series.id)
    topic = SeriesTopic(
        series_id=series.id,
        text=clean,
        position=len(current),
        status=TopicStatus.QUEUED,
        created_at=now,
    )
    session.add(topic)
    session.flush()
    return topic


def move_topic(session: Session, series: Series, topic_id: int, position: object) -> None:
    """AC-14.5: QUEUED konuyu 1 tabanlı yeni sıraya taşır; IN_PROGRESS → TOPIC_STATE_INVALID."""
    topic = get_topic(session, series, topic_id)
    _ensure_editable(series)
    if topic.status is not TopicStatus.QUEUED:
        raise AppError("TOPIC_STATE_INVALID")
    current = queued(session, series.id)
    if (
        not isinstance(position, int)
        or isinstance(position, bool)
        or not 1 <= position <= len(current)
    ):
        raise AppError("VALIDATION_ERROR", fields={"position": "VALIDATION_ERROR"})
    current.remove(topic)
    current.insert(position - 1, topic)
    _renumber(current)
    session.flush()


def remove_topic(session: Session, series: Series, topic_id: int) -> None:
    """5.6 son satır: kullanıcı QUEUED konuyu siler → REMOVED; başka durumda TOPIC_STATE_INVALID."""
    topic = get_topic(session, series, topic_id)
    _ensure_editable(series)
    if topic.status is not TopicStatus.QUEUED:
        raise AppError("TOPIC_STATE_INVALID")
    topic.status = TopicStatus.REMOVED
    session.flush()
    _renumber(queued(session, series.id))
    session.flush()


# --- Sistem olayları (SRS 5.6; seri çalıştırması ve yayın durumları, T12) --------------


def take_head(session: Session, series_id: int) -> SeriesTopic | None:
    """5.6 satır 2: çalıştırma kuyruğun başındaki konuyu alır → IN_PROGRESS (kuyruk boşsa None)."""
    current = queued(session, series_id)
    if not current:
        return None
    head = current.pop(0)
    head.status = TopicStatus.IN_PROGRESS
    _renumber(current)
    session.flush()
    return head


def requeue_front(session: Session, topic: SeriesTopic) -> None:
    """5.6 satır 3 ve 5: çalıştırma SKIPPED veya yayın EXPIRED/FAILED/CANCELLED → QUEUED (baş).

    Sistem işlemidir: kuyruk sınırına bakılmaz (konu zaten serinindi; K-48).
    """
    current = queued(session, topic.series_id)
    topic.status = TopicStatus.QUEUED
    topic.published_at = None
    _renumber([topic, *current])
    session.flush()


def mark_published(session: Session, topic: SeriesTopic, published_at: datetime) -> None:
    """5.6 satır 4: konunun yayını PUBLISHED → PUBLISHED (yayın zamanı kaydedilir)."""
    topic.status = TopicStatus.PUBLISHED
    topic.published_at = published_at
    session.flush()


def mark_rejected(session: Session, topic: SeriesTopic) -> None:
    """5.6 satır 6: konunun yayını REJECTED → REMOVED."""
    topic.status = TopicStatus.REMOVED
    session.flush()


# --- AI konu önerisi (FR-17b; T11.4, K-49) -------------------------------------------

SUGGESTION_COUNT = 5


def _clean_suggestion(
    item: object, known: list[TopicFact], now: datetime, banned: list[str]
) -> str | None:
    """Geçerli öneri metni ya da None (BR-01, BR-15 tekrarı, BR-13 yasaklı kelime)."""
    if not isinstance(item, str) or not valid_topic(item):
        return None
    text = normalize_topic(item)
    if is_duplicate(text, known, now) or find_violations(text, banned):
        return None
    return text


def _ask(
    suggester: TopicSuggester, brand: BrandContext, pillar: str, exclude: tuple[str, ...]
) -> object:
    try:
        return call_ai(suggester.suggest_topics, brand=brand, pillar=pillar, exclude=exclude)
    except AppError as err:
        if err.code == "AI_INVALID_OUTPUT":  # FR-17b yalnızca AI_SERVICE_UNAVAILABLE tanımlar
            raise AppError("AI_SERVICE_UNAVAILABLE") from None
        raise


def suggest_topics(
    session: Session,
    clock: Clock,
    series: Series,
    brand: BrandContext,
    suggester: TopicSuggester,
) -> list[str]:
    """En fazla 5 öneri; kuyruktakiler ve BR-15'e göre tekrar sayılanlar, BR-01'e uymayanlar,
    yasaklı kelime içerenler ve liste içi tekrarlar ayıklanır. Kuyruğa eklenmez."""
    now = clock.now()
    known = facts(session, series.id)
    exclude = tuple(
        f.text
        for f in known
        if f.status is not TopicStatus.REMOVED and is_duplicate(f.text, known, now)
    )
    raw = _ask(suggester, brand, series.pillar, exclude)
    picked: dict[str, str] = {}
    for item in raw if isinstance(raw, list) else []:
        text = _clean_suggestion(item, known, now, list(brand.banned_words))
        if text is not None:
            picked.setdefault(topic_key(text), text)
    return list(picked.values())[:SUGGESTION_COUNT]
