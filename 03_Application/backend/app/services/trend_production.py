"""Trend fikrinden üretim (FR-24, BR-01, BR-15; T24.5, K-117).

Konu = fikir başlığı + " — " + kanca (BR-01 sınırına kelime sınırında kırpılır). Fikir birden
çok kez kullanılabilir; her kullanım `use_count`'u artırır, proje/konu `trend_idea_id` taşır.
"""

from collections.abc import Mapping
from typing import Any, cast

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import Clock
from app.config import PlatformProfile
from app.enums import Platform
from app.errors import AppError
from app.models.project import VideoProject
from app.models.series import Series, SeriesTopic
from app.models.trend import TrendIdea, TrendReport, TrendVideo
from app.models.user import User
from app.rules.project import TOPIC_LENGTH
from app.services import topics
from app.services.projects import create_project


def _clip(text: str, limit: int) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    return cut[: cut.rfind(" ")] if " " in cut else cut


def idea_topic(idea: TrendIdea) -> str:
    return _clip(f"{idea.title} — {idea.hook}", TOPIC_LENGTH[1])


def owned_idea(session: Session, user: User, idea_id: int) -> TrendIdea:
    """NFR-04: başkasının fikri yok sayılır (404)."""
    idea = session.get(TrendIdea, idea_id)
    if idea is None:
        raise AppError("NOT_FOUND")
    report = session.get_one(TrendReport, idea.report_id)
    if report.user_id != user.id:
        raise AppError("NOT_FOUND")
    return idea


def create_project_from_idea(
    session: Session,
    clock: Clock,
    user: User,
    idea_id: int,
    data: Mapping[str, Any],
    profiles: Mapping[Platform, PlatformProfile],
) -> VideoProject:
    idea = owned_idea(session, user, idea_id)
    project = create_project(session, clock, user, {**data, "topic": idea_topic(idea)}, profiles)
    project.trend_idea_id = idea.id
    idea.use_count += 1
    session.flush()
    return project


def add_idea_to_series(
    session: Session, clock: Clock, user: User, idea_id: int, series: Series
) -> SeriesTopic:
    """BR-15 (kuyruk dolu, tekrar, düzenlenebilir durum) `topics.add_topic`'te denetlenir."""
    idea = owned_idea(session, user, idea_id)
    topic = topics.add_topic(session, clock, series, idea_topic(idea))
    topic.trend_idea_id = idea.id
    idea.use_count += 1
    session.flush()
    return topic


def trend_inspiration(session: Session, idea_id: int) -> str:
    """FR-24(a) senaryo bağlamı: kanca, sahne taslağı, kaynak analizleri (başlıklar hariç;
    BR-20 kopyalama yasağı yüzünden kaynak başlığı istemde yer almaz)."""
    idea = session.get(TrendIdea, idea_id)
    if idea is None:
        return ""
    lines = [f"Kanca: {idea.hook}", "Sahne taslağı: " + "; ".join(idea.outline)]
    videos = session.scalars(
        select(TrendVideo).where(TrendVideo.id.in_(idea.source_video_ids)).order_by(TrendVideo.id)
    ).all()
    for v in videos:
        a = v.analysis or {}
        lines.append(
            f"İlham alınan video: Konu: {a.get('topic', '')}; Kanca: {a.get('hook', '')}; "
            f"Anlatım: {a.get('style', '')}; Görsel: {a.get('visual', '')}; "
            f"Neden ilgi gördü: {a.get('why', '')}"
        )
    return "\n".join(lines)


def idea_links(session: Session, idea_ids: list[int]) -> dict[int, dict[str, list[Any]]]:
    """FR-24(c): fikir → oluşturulan proje kimlikleri ve seri konuları."""
    links: dict[int, dict[str, list[Any]]] = {i: {"projects": [], "topics": []} for i in idea_ids}
    if not idea_ids:
        return links
    for pid, iid in session.execute(
        select(VideoProject.id, VideoProject.trend_idea_id)
        .where(VideoProject.trend_idea_id.in_(idea_ids), VideoProject.series_run_id.is_(None))
        .order_by(VideoProject.id)
    ):
        links[cast(int, iid)]["projects"].append(pid)
    for tid, sid, iid in session.execute(
        select(SeriesTopic.id, SeriesTopic.series_id, SeriesTopic.trend_idea_id)
        .where(SeriesTopic.trend_idea_id.in_(idea_ids))
        .order_by(SeriesTopic.id)
    ):
        links[cast(int, iid)]["topics"].append({"series_id": sid, "topic_id": tid})
    return links
