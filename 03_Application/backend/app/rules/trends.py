"""Trend raporu kuralları (BR-20, BR-21, BR-22, FR-23; saf fonksiyonlar, T24.1).

- BR-21: günde (İstanbul) en fazla 3 rapor (FAILED sayılmaz); çalışan rapor varken yenisi yok.
  İkisi birden sağlanmıyorsa çalışan rapor önce bildirilir.
- BR-22: kaynak video uygunluğu ve günlük ortalama izlenme.
- FR-23(d): analiz alanları 1–300 karakter.
- BR-20: fikir doğrulaması; geçersizlik nedenleri sabit adlarla döner (servis yeniden üretir).
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta

from app.clock import ISTANBUL, to_istanbul
from app.errors import AppError
from app.rules.banned_words import find_violations
from app.rules.text import tr_casefold

DAILY_REPORT_LIMIT = 3
MAX_SOURCE_AGE = timedelta(days=30)
MAX_DURATION_S = 60
MIN_VIEWS = 1000
MAX_SOURCES = 10
ANALYSIS_FIELDS = ("topic", "hook", "style", "visual", "why")
ANALYSIS_MAX = 300
TITLE_MAX = 100
HOOK_MAX = 200
OUTLINE_MIN, OUTLINE_MAX, OUTLINE_ITEM_MAX = 3, 8, 200
_WORD = r"[^\W_]"


# --- BR-21 ---------------------------------------------------------------------------


def istanbul_day_bounds(now: datetime) -> tuple[datetime, datetime]:
    """`now`'ın İstanbul takvim gününün UTC başlangıç/bitişi."""
    local = to_istanbul(now)
    start = datetime(local.year, local.month, local.day, tzinfo=ISTANBUL)
    return start.astimezone(now.tzinfo), (start + timedelta(days=1)).astimezone(now.tzinfo)


def ensure_can_start(*, reports_today: int, has_active: bool) -> None:
    if has_active:
        raise AppError("TREND_REPORT_RUNNING")
    if reports_today >= DAILY_REPORT_LIMIT:
        raise AppError("TREND_LIMIT_EXCEEDED")


# --- BR-22 ---------------------------------------------------------------------------


@dataclass(frozen=True)
class VideoCandidate:
    platform_video_id: str
    title: str
    channel: str
    duration_s: int
    views: int
    published_at: datetime
    thumbnail_url: str
    is_public: bool = True
    language: str | None = None  # YouTube defaultAudioLanguage/defaultLanguage (ör. "tr")


def is_eligible(video: VideoCandidate, *, started_at: datetime, language: str) -> bool:
    """VARSAYIM (K-113): dili bilinmeyen video kabul edilir (arama TR bölge/dil ile sınırlı)."""
    if not video.is_public or video.duration_s > MAX_DURATION_S or video.views < MIN_VIEWS:
        return False
    if not started_at - MAX_SOURCE_AGE <= video.published_at <= started_at:
        return False
    if video.language is None:
        return True
    return video.language.lower().split("-")[0] == language.lower()


def daily_average_views(views: int, published_at: datetime, now: datetime) -> float:
    full_days = (now - published_at) // timedelta(days=1)
    return views / max(1, full_days)


def select_sources(
    candidates: Iterable[VideoCandidate], *, started_at: datetime, language: str
) -> list[VideoCandidate]:
    """FR-23(c): tekrarlar ayıklanır (ilk görülen kalır), uygunlar günlük ortalama
    izlenmeye göre sıralanır, en fazla 10."""
    unique: dict[str, VideoCandidate] = {}
    for c in candidates:
        unique.setdefault(c.platform_video_id, c)
    eligible = [
        c for c in unique.values() if is_eligible(c, started_at=started_at, language=language)
    ]
    eligible.sort(
        key=lambda c: daily_average_views(c.views, c.published_at, started_at), reverse=True
    )
    return eligible[:MAX_SOURCES]


# --- FR-23(d) -------------------------------------------------------------------------


def _text_ok(value: object, maximum: int) -> bool:
    return isinstance(value, str) and len(value.strip()) >= 1 and len(value) <= maximum


def analysis_is_valid(analysis: Mapping[str, object]) -> bool:
    return all(_text_ok(analysis.get(k), ANALYSIS_MAX) for k in ANALYSIS_FIELDS)


# --- BR-20 ---------------------------------------------------------------------------


@dataclass(frozen=True)
class IdeaDraft:
    title: str
    hook: str
    outline: list[str]
    source_ids: list[str]  # kaynak videoların platform kimlikleri


def _norm(text: str) -> str:
    return " ".join(tr_casefold(text).split())


def _mentions(text: str, name: str) -> bool:
    needle = _norm(name)
    if not needle:
        return False
    return re.search(rf"(?<!{_WORD}){re.escape(needle)}(?!{_WORD})", _norm(text)) is not None


def _shape_problems(draft: IdeaDraft) -> list[str]:
    problems = []
    if not _text_ok(draft.title, TITLE_MAX):
        problems.append("title")
    if not _text_ok(draft.hook, HOOK_MAX):
        problems.append("hook")
    items_ok = all(_text_ok(item, OUTLINE_ITEM_MAX) for item in draft.outline)
    if not (OUTLINE_MIN <= len(draft.outline) <= OUTLINE_MAX and items_ok):
        problems.append("outline")
    return problems


def _content_problems(
    draft: IdeaDraft, sources: Mapping[str, tuple[str, str]], banned_words: list[str]
) -> list[str]:
    texts = [draft.title, draft.hook, *draft.outline]
    checks = {
        "sources": not draft.source_ids or any(s not in sources for s in draft.source_ids),
        "banned_word": any(find_violations(t, banned_words) for t in texts),
        "copied_title": any(_norm(draft.title) == _norm(t) for t, _ in sources.values()),
        "channel_name": any(_mentions(t, ch) for t in texts for _, ch in sources.values()),
    }
    return [name for name, failed in checks.items() if failed]


def idea_problems(
    draft: IdeaDraft, *, sources: Mapping[str, tuple[str, str]], banned_words: list[str]
) -> list[str]:
    """Geçersizlik nedenleri (boşsa geçerli). `sources`: kimlik → (başlık, kanal)."""
    return _shape_problems(draft) + _content_problems(draft, sources, banned_words)
