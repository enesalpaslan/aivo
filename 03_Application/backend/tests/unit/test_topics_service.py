"""T11.3 — konu kuyruğu servisi ve SRS 5.6 yaşam döngüsü (her tablo satırı bir test; K-48)."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.adapters.base import (
    AdapterInvalidOutput,
    AdapterTimeout,
    AdapterUnavailable,
    BrandContext,
)
from app.clock import FakeClock
from app.enums import (
    ApprovalMode,
    Language,
    Role,
    SeriesStatus,
    TopicStatus,
    VisualStyle,
    Voice,
)
from app.errors import AppError
from app.models.series import Series, SeriesTopic
from app.models.user import User
from app.rules.topics import QUEUE_MAX
from app.services import topics

T0 = datetime(2027, 3, 1, 12, 0, tzinfo=UTC)
pytestmark = pytest.mark.req("FR-17")


class Q:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.clock = FakeClock(T0)
        user = User(email="elif@kahveci.test", password_hash="x", role=Role.BUSINESS, created_at=T0)
        db.add(user)
        db.flush()
        self.series = Series(
            user_id=user.id,
            name="Demleme",
            pillar="Kahve demleme ipuçları",
            social_account_id=None,
            days=["TUE"],
            time="18:00",
            language=Language.TR,
            voice=Voice.TR_FEMALE,
            visual_style=VisualStyle.MINIMAL,
            target_duration=45,
            approval_mode=ApprovalMode.MANUAL_APPROVAL,
            status=SeriesStatus.PAUSED,
            created_at=T0,
            updated_at=T0,
        )
        db.add(self.series)
        db.flush()

    def add(self, text: str) -> SeriesTopic:
        return topics.add_topic(self.db, self.clock, self.series, text)

    def order(self) -> list[str]:
        return [t.text for t in topics.queued(self.db, self.series.id)]


@pytest.fixture
def q(db: Session) -> Q:
    return Q(db)


def _err(fn: object, code: str) -> None:
    with pytest.raises(AppError) as err:
        fn()  # type: ignore[operator]
    assert err.value.code == code


def test_add_appends_to_end(q: Q) -> None:
    """AC-14.1 + 5.6 satır 1: 2 konu varken eklenen 3. sıraya, QUEUED."""
    q.add("Filtre kahve için öğütme")
    q.add("Su sıcaklığı ne olmalı")
    topic = q.add("  V60 ile filtre kahve nasıl demlenir  ")
    assert (topic.status, topic.text) == (TopicStatus.QUEUED, "V60 ile filtre kahve nasıl demlenir")
    assert q.order()[2] == "V60 ile filtre kahve nasıl demlenir"


@pytest.mark.req("BR-01", "BR-15")
@pytest.mark.parametrize(
    ("text", "ok"),
    [
        ("a" * 9, False),
        ("a" * 10, True),
        ("a" * 500, True),
        ("a" * 501, False),
        (None, False),
        (42, False),
    ],
)
def test_text_bounds(q: Q, text: object, ok: bool) -> None:
    if ok:
        q.add(text)  # type: ignore[arg-type]
    else:
        with pytest.raises(AppError) as err:
            q.add(text)  # type: ignore[arg-type]
        assert err.value.fields == {"text": "VALIDATION_ERROR"}


@pytest.mark.req("BR-15")
def test_queue_full_at_100(q: Q) -> None:
    """AC-14.3: 99 konu varken eklenir (100. konu); 100 varken 101. → QUEUE_FULL."""
    for i in range(QUEUE_MAX - 1):
        q.add(f"Kahve konusu numara {i}")
    q.add("Yüzüncü kahve konusu")
    assert len(q.order()) == 100
    _err(lambda: q.add("Yüz birinci kahve konusu"), "QUEUE_FULL")


@pytest.mark.req("BR-15")
def test_full_queue_counts_only_queued(q: Q) -> None:
    for i in range(QUEUE_MAX):
        q.add(f"Kahve konusu numara {i}")
    topics.take_head(q.db, q.series.id)  # biri IN_PROGRESS → kuyrukta 99
    q.add("Yeni kahve konusu metni")


@pytest.mark.req("BR-15")
def test_duplicate_of_queued(q: Q) -> None:
    """AC-14.2."""
    q.add("V60 ile filtre kahve nasıl demlenir")
    _err(lambda: q.add("v60 ile filtre kahve nasıl demlenir "), "TOPIC_DUPLICATE")


@pytest.mark.req("BR-15")
@pytest.mark.parametrize(("days", "dup"), [(29, True), (30, True), (31, False)])
def test_duplicate_of_recently_published(q: Q, days: int, dup: bool) -> None:
    topic = q.add("V60 ile filtre kahve nasıl demlenir")
    topics.take_head(q.db, q.series.id)
    topics.mark_published(q.db, topic, T0)
    q.clock.advance(timedelta(days=days))
    if dup:
        _err(lambda: q.add("V60 ile filtre kahve nasıl demlenir"), "TOPIC_DUPLICATE")
    else:
        assert q.add("V60 ile filtre kahve nasıl demlenir").status is TopicStatus.QUEUED


def test_removed_topic_can_be_added_again(q: Q) -> None:
    topic = q.add("V60 ile filtre kahve nasıl demlenir")
    topics.remove_topic(q.db, q.series, topic.id)
    q.add("V60 ile filtre kahve nasıl demlenir")


def test_move_third_to_first(q: Q) -> None:
    """AC-14.5: 3. konu 1. sıraya; bir sonraki üretim bu konuyu alır."""
    ids = [q.add(f"Kahve konusu numara {i}").id for i in range(3)]
    topics.move_topic(q.db, q.series, ids[2], 1)
    assert q.order() == ["Kahve konusu numara 2", "Kahve konusu numara 0", "Kahve konusu numara 1"]
    head = topics.take_head(q.db, q.series.id)
    assert head is not None and head.id == ids[2]


@pytest.mark.parametrize("position", [0, 4, -1, "1", True, None, 1.0])
def test_move_position_bounds(q: Q, position: object) -> None:
    ids = [q.add(f"Kahve konusu numara {i}").id for i in range(3)]
    with pytest.raises(AppError) as err:
        topics.move_topic(q.db, q.series, ids[0], position)
    assert err.value.fields == {"position": "VALIDATION_ERROR"}


def test_move_to_last(q: Q) -> None:
    ids = [q.add(f"Kahve konusu numara {i}").id for i in range(3)]
    topics.move_topic(q.db, q.series, ids[0], 3)
    assert q.order()[-1] == "Kahve konusu numara 0"


@pytest.mark.parametrize(
    "status", [TopicStatus.IN_PROGRESS, TopicStatus.PUBLISHED, TopicStatus.REMOVED]
)
def test_only_queued_can_be_moved_or_removed(q: Q, status: TopicStatus) -> None:
    """SRS 5.6: IN_PROGRESS silinemez ve taşınamaz (TOPIC_STATE_INVALID)."""
    q.add("Kahve konusu numara 0")
    topic = q.add("Kahve konusu numara 1")
    topic.status = status
    q.db.flush()
    _err(lambda: topics.move_topic(q.db, q.series, topic.id, 1), "TOPIC_STATE_INVALID")
    _err(lambda: topics.remove_topic(q.db, q.series, topic.id), "TOPIC_STATE_INVALID")


def test_stopped_series_queue_is_frozen(q: Q) -> None:
    topic = q.add("Kahve konusu numara 0")
    q.series.status = SeriesStatus.STOPPED
    _err(lambda: q.add("Kahve konusu numara 1"), "SERIES_STATE_INVALID")
    _err(lambda: topics.move_topic(q.db, q.series, topic.id, 1), "SERIES_STATE_INVALID")
    _err(lambda: topics.remove_topic(q.db, q.series, topic.id), "SERIES_STATE_INVALID")


@pytest.mark.parametrize("status", [SeriesStatus.ACTIVE, SeriesStatus.PAUSED])
def test_active_and_paused_queue_editable(q: Q, status: SeriesStatus) -> None:
    q.series.status = status
    topic = q.add("Kahve konusu numara 0")
    topics.remove_topic(q.db, q.series, topic.id)


def test_topic_of_other_series_is_404(q: Q) -> None:
    topic = q.add("Kahve konusu numara 0")
    other = Series(
        **{
            c: getattr(q.series, c)
            for c in (
                "user_id",
                "name",
                "pillar",
                "days",
                "time",
                "language",
                "voice",
                "visual_style",
                "target_duration",
                "approval_mode",
                "status",
                "created_at",
                "updated_at",
            )
        }
    )
    q.db.add(other)
    q.db.flush()
    _err(lambda: topics.remove_topic(q.db, other, topic.id), "NOT_FOUND")
    _err(lambda: topics.remove_topic(q.db, q.series, 999), "NOT_FOUND")


# --- SRS 5.6 yaşam döngüsü tablosu (satır başına bir test) --------------------------


def test_row2_run_takes_head(q: Q) -> None:
    first = q.add("Kahve konusu numara 0")
    q.add("Kahve konusu numara 1")
    head = topics.take_head(q.db, q.series.id)
    assert head is first and first.status is TopicStatus.IN_PROGRESS
    assert q.order() == ["Kahve konusu numara 1"]


def test_row2_empty_queue_gives_none(q: Q) -> None:
    assert topics.take_head(q.db, q.series.id) is None


def test_row3_skipped_run_returns_topic_to_front(q: Q) -> None:
    head = q.add("Kahve konusu numara 0")
    q.add("Kahve konusu numara 1")
    topics.take_head(q.db, q.series.id)
    q.add("Kahve konusu numara 2")
    topics.requeue_front(q.db, head)
    assert head.status is TopicStatus.QUEUED
    assert q.order() == ["Kahve konusu numara 0", "Kahve konusu numara 1", "Kahve konusu numara 2"]


def test_row4_published_records_time(q: Q) -> None:
    topic = q.add("Kahve konusu numara 0")
    topics.take_head(q.db, q.series.id)
    topics.mark_published(q.db, topic, T0 + timedelta(days=1))
    assert (topic.status, topic.published_at) == (TopicStatus.PUBLISHED, T0 + timedelta(days=1))


def test_row5_expired_failed_cancelled_post_returns_to_front_even_if_full(q: Q) -> None:
    head = q.add("Kahve konusu numara 0")
    topics.take_head(q.db, q.series.id)
    for i in range(1, QUEUE_MAX + 1):
        q.add(f"Kahve konusu numara {i}")
    topics.requeue_front(q.db, head)  # sistem işlemi: sınır uygulanmaz (K-48)
    assert q.order()[0] == "Kahve konusu numara 0"
    assert len(q.order()) == QUEUE_MAX + 1


def test_row6_rejected_post_removes_topic(q: Q) -> None:
    topic = q.add("Kahve konusu numara 0")
    topics.take_head(q.db, q.series.id)
    topics.mark_rejected(q.db, topic)
    assert topic.status is TopicStatus.REMOVED


def test_row7_user_removes_queued_topic(q: Q) -> None:
    q.add("Kahve konusu numara 0")
    second = q.add("Kahve konusu numara 1")
    q.add("Kahve konusu numara 2")
    topics.remove_topic(q.db, q.series, second.id)
    assert second.status is TopicStatus.REMOVED
    assert q.order() == ["Kahve konusu numara 0", "Kahve konusu numara 2"]
    assert [t.position for t in topics.queued(q.db, q.series.id)] == [0, 1]


def test_visible_topics_in_progress_first(q: Q) -> None:
    q.add("Kahve konusu numara 0")
    q.add("Kahve konusu numara 1")
    topics.take_head(q.db, q.series.id)
    assert [t.status for t in topics.visible_topics(q.db, q.series.id)] == [
        TopicStatus.IN_PROGRESS,
        TopicStatus.QUEUED,
    ]


# --- AI konu önerisi (FR-17b; T11.4, K-49) ------------------------------------------

BRAND = BrandContext(
    business_name="Moda Kahve",
    sector="FOOD_BEVERAGE",
    audience="Kadıköy kahve severler",
    tone="FRIENDLY",
    cta=None,
    banned_words=("ucuz",),
)


class FakeSuggester:
    def __init__(self, result: object = None, error: Exception | None = None) -> None:
        self.result = result
        self.error = error
        self.calls: list[dict[str, object]] = []

    def suggest_topics(self, **kw: object) -> object:
        self.calls.append(kw)
        if self.error:
            raise self.error
        return self.result


def _suggest(q: Q, fake: FakeSuggester) -> list[str]:
    return topics.suggest_topics(q.db, q.clock, q.series, BRAND, fake)  # type: ignore[arg-type]


@pytest.mark.req("BR-15")
def test_suggest_excludes_queue_and_duplicates(q: Q) -> None:
    """AC-14.4: kuyruktaki, üretimdeki ve son 30 günde yayınlanan konular adaptöre hariç tutulmak
    üzere gönderilir ve dönen listede yine de varsa ayıklanır; kaldırılan ve eski yayın serbest."""
    q.add("V60 ile filtre kahve")
    in_progress = q.add("Öğütme inceliği rehberi")
    topics.move_topic(q.db, q.series, in_progress.id, 1)
    topics.take_head(q.db, q.series.id)  # Öğütme → IN_PROGRESS
    old = q.add("Eski yayınlanmış konu")
    topics.move_topic(q.db, q.series, old.id, 1)
    topics.take_head(q.db, q.series.id)
    topics.mark_published(q.db, old, T0 - timedelta(days=40))
    removed = q.add("Kaldırılmış bir konu")
    topics.remove_topic(q.db, q.series, removed.id)
    fake = FakeSuggester(
        [
            "v60 ile filtre kahve ",  # kuyrukta
            "Soğuk demleme nasıl yapılır",
            "Eski yayınlanmış konu",  # 40 gün önce: serbest
            "Kaldırılmış bir konu",  # REMOVED: serbest
            "Soğuk demleme nasıl yapılır",  # liste içi tekrar
            "kısa",  # BR-01
            "En ucuzu bizde kahve fırsatı",  # yasaklı kelime
            "Latte art için ipuçları",
            "Espresso ile filtre farkı",
        ]
    )
    assert _suggest(q, fake) == [
        "Soğuk demleme nasıl yapılır",
        "Eski yayınlanmış konu",
        "Kaldırılmış bir konu",
        "Latte art için ipuçları",
        "Espresso ile filtre farkı",
    ]
    call = fake.calls[0]
    assert call["pillar"] == "Kahve demleme ipuçları"
    assert set(call["exclude"]) == {"V60 ile filtre kahve", "Öğütme inceliği rehberi"}  # type: ignore[arg-type]
    assert q.order() == ["V60 ile filtre kahve"]  # öneri kuyruğa eklenmez


def test_suggest_caps_at_five_and_tolerates_bad_items(q: Q) -> None:
    fake = FakeSuggester([f"Kahve önerisi numara {i}" for i in range(8)] + [None, 3])
    assert len(_suggest(q, fake)) == 5
    assert _suggest(q, FakeSuggester(["Tek geçerli kahve konusu", 5])) == [
        "Tek geçerli kahve konusu"
    ]
    assert _suggest(q, FakeSuggester("liste değil")) == []


@pytest.mark.parametrize(
    "error",
    [AdapterTimeout("x"), AdapterUnavailable("x"), AdapterInvalidOutput("x"), RuntimeError("x")],
)
def test_suggest_ai_errors(q: Q, error: Exception) -> None:
    """FR-17b: AI hatasında AI_SERVICE_UNAVAILABLE; kuyruk değişmez."""
    q.add("V60 ile filtre kahve")
    _err(lambda: _suggest(q, FakeSuggester(error=error)), "AI_SERVICE_UNAVAILABLE")
    assert q.order() == ["V60 ile filtre kahve"]
