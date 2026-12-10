"""T5.6 — GET /api/projects ve /api/projects/{id} (FR-13a, NFR-04b)."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.enums import Language, Platform, ProjectStatus, VisualStyle, Voice
from app.models.project import VideoProject
from tests.api.test_projects_create import BODY
from tests.api.test_projects_script import _login

URL = "/api/projects"
# 15.06.2026 00:30 İstanbul = 14.06.2026 21:30 UTC
BASE = datetime(2026, 6, 14, 21, 30, tzinfo=UTC)


@pytest.fixture
def elif_(client: TestClient) -> dict[str, str]:
    return _login(client, "elif@kahveci.test")


def _me(client: TestClient, headers: dict[str, str]) -> int:
    return int(client.get("/api/auth/me", headers=headers).json()["id"])


def _add(
    client: TestClient,
    user_id: int,
    n: int,
    *,
    start: datetime = BASE,
    step: timedelta = timedelta(hours=1),
    status: ProjectStatus = ProjectStatus.DRAFT,
    platforms: list[Platform] | None = None,
) -> None:
    factory: sessionmaker[Session] = client.app.state.session_factory  # type: ignore[attr-defined]
    with factory() as s:
        for i in range(n):
            at = start + step * i
            s.add(
                VideoProject(
                    user_id=user_id,
                    topic=f"Konu numarası {at.isoformat()}",
                    target_platforms=platforms or [Platform.TIKTOK],
                    language=Language.TR,
                    voice=Voice.TR_FEMALE,
                    visual_style=VisualStyle.MINIMAL,
                    target_duration=30,
                    status=status,
                    created_at=at,
                    updated_at=at,
                )
            )
        s.commit()


@pytest.mark.req("FR-13")
def test_pagination_20_per_page_newest_first(client: TestClient, elif_: dict[str, str]) -> None:
    _add(client, _me(client, elif_), 45)
    first = client.get(URL, headers=elif_).json()
    assert (first["page"], first["page_size"], first["total"]) == (1, 20, 45)
    assert len(first["items"]) == 20
    times = [i["created_at"] for i in first["items"]]
    assert times == sorted(times, reverse=True)
    third = client.get(URL, params={"page": 3}, headers=elif_).json()
    assert len(third["items"]) == 5
    assert client.get(URL, params={"page": 4}, headers=elif_).json()["items"] == []
    assert "scenes" not in first["items"][0]


@pytest.mark.req("FR-13")
def test_empty_list(client: TestClient, elif_: dict[str, str]) -> None:
    assert client.get(URL, headers=elif_).json() == {
        "items": [],
        "page": 1,
        "page_size": 20,
        "total": 0,
    }


@pytest.mark.req("FR-13")
def test_status_filter(client: TestClient, elif_: dict[str, str]) -> None:
    me = _me(client, elif_)
    _add(client, me, 2)
    _add(client, me, 3, status=ProjectStatus.RENDERED)
    body = client.get(URL, params={"status": "RENDERED"}, headers=elif_).json()
    assert body["total"] == 3
    assert {i["status"] for i in body["items"]} == {"RENDERED"}


@pytest.mark.req("FR-13")
def test_platform_filter(client: TestClient, elif_: dict[str, str]) -> None:
    me = _me(client, elif_)
    _add(client, me, 2, platforms=[Platform.YOUTUBE_SHORTS, Platform.INSTAGRAM_REELS])
    _add(client, me, 1, platforms=[Platform.TIKTOK])
    yt = client.get(URL, params={"platform": "YOUTUBE_SHORTS"}, headers=elif_).json()
    ig = client.get(URL, params={"platform": "INSTAGRAM_REELS"}, headers=elif_).json()
    tt = client.get(URL, params={"platform": "TIKTOK"}, headers=elif_).json()
    assert (yt["total"], ig["total"], tt["total"]) == (2, 2, 1)


@pytest.mark.req("FR-13", "C-04")
def test_date_range_uses_istanbul_days_inclusive(client: TestClient, elif_: dict[str, str]) -> None:
    # 4 proje, birer gün arayla: İstanbul 15, 16, 17, 18 Haziran 00:30
    _add(client, _me(client, elif_), 4, step=timedelta(days=1))
    one_day = {"created_from": "2026-06-15", "created_to": "2026-06-15"}
    assert client.get(URL, params=one_day, headers=elif_).json()["total"] == 1
    span = {"created_from": "2026-06-16", "created_to": "2026-06-17"}
    assert client.get(URL, params=span, headers=elif_).json()["total"] == 2
    since = {"created_from": "2026-06-17"}
    assert client.get(URL, params=since, headers=elif_).json()["total"] == 2
    until = {"created_to": "2026-06-14"}  # UTC'de 14'ü ama İstanbul'da 15'i
    assert client.get(URL, params=until, headers=elif_).json()["total"] == 0


@pytest.mark.req("FR-13", "NFR-05")
@pytest.mark.parametrize(
    ("params", "field"),
    [
        ({"status": "PUBLISHED"}, "status"),
        ({"platform": "FACEBOOK"}, "platform"),
        ({"created_from": "15.06.2026"}, "created_from"),
        ({"page": 0}, "page"),
        ({"created_from": "2026-06-17", "created_to": "2026-06-16"}, "created_to"),
    ],
)
def test_invalid_filters(
    client: TestClient, elif_: dict[str, str], params: dict[str, Any], field: str
) -> None:
    resp = client.get(URL, params=params, headers=elif_)
    assert resp.status_code == 400
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"
    assert field in resp.json()["error"]["fields"]


@pytest.mark.req("NFR-04", "FR-13")
def test_only_own_projects_listed_and_detail_404(client: TestClient, elif_: dict[str, str]) -> None:
    mine = client.post(URL, json=BODY, headers=elif_).json()
    other = _login(client, "ayse@butik.test")
    _add(client, _me(client, other), 3)
    assert client.get(URL, headers=elif_).json()["total"] == 1
    assert client.get(URL, headers=other).json()["total"] == 3
    resp = client.get(f"{URL}/{mine['id']}", headers=other)
    assert resp.status_code == 404
    assert resp.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.req("FR-13")
def test_detail_includes_scenes(client: TestClient, elif_: dict[str, str]) -> None:
    created = client.post(URL, json=BODY, headers=elif_).json()
    client.post(f"{URL}/{created['id']}/script", headers=elif_)
    detail = client.get(f"{URL}/{created['id']}", headers=elif_).json()
    assert detail["status"] == "SCRIPT_READY"
    assert len(detail["scenes"]) >= 3
    assert client.get(f"{URL}/999", headers=elif_).status_code == 404
