"""GET /api/posts?series_id (FR-13a; K-52): serinin çalıştırmalarının ürettiği yayınlar."""

# ruff: noqa: F811
from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.enums import Language, PostStatus, ProjectStatus, SeriesRunStatus, VisualStyle, Voice
from app.models.post import ScheduledPost
from app.models.project import VideoProject
from app.models.series import SeriesRun
from tests.api.test_series_api import T0, _body, _factory, setup  # noqa: F401

pytestmark = pytest.mark.req("FR-13")


def _post(client: TestClient, uid: int, account: int, series_id: int | None, n: int) -> int:
    with _factory(client)() as s:
        p = VideoProject(
            user_id=uid,
            topic="Filtre kahve nasıl demlenir?",
            target_platforms=["INSTAGRAM_REELS"],
            language=Language.TR,
            voice=Voice.TR_FEMALE,
            visual_style=VisualStyle.MINIMAL,
            target_duration=30,
            status=ProjectStatus.RENDERED,
            created_at=T0,
            updated_at=T0,
        )
        s.add(p)
        s.flush()
        at = T0 + timedelta(days=n)
        post = ScheduledPost(
            project_id=p.id,
            social_account_id=account,
            platform="INSTAGRAM_REELS",
            account_handle="@modakahve",
            scheduled_at=at,
            caption_text="x",
            status=PostStatus.SCHEDULED,
            created_at=T0,
        )
        s.add(post)
        s.flush()
        if series_id is not None:
            s.add(
                SeriesRun(
                    series_id=series_id,
                    slot_at=at,
                    status=SeriesRunStatus.COMPLETED,
                    project_id=p.id,
                    post_id=post.id,
                    created_at=T0,
                )
            )
        s.commit()
        return post.id


def test_series_filter(client: TestClient, setup: dict[str, Any]) -> None:
    h = setup["h"]
    sid = client.post("/api/series", json=_body(setup), headers=h).json()["id"]
    other_sid = client.post("/api/series", json=_body(setup, name="Kış menüsü"), headers=h).json()[
        "id"
    ]
    mine = [_post(client, setup["uid"], setup["ig"], sid, n) for n in (1, 2)]
    _post(client, setup["uid"], setup["ig"], other_sid, 3)
    _post(client, setup["uid"], setup["ig"], None, 4)  # elle planlanan

    got = client.get(f"/api/posts?series_id={sid}", headers=h).json()
    assert [p["id"] for p in got["items"]] == mine[::-1]
    assert got["total"] == 2
    assert client.get("/api/posts", headers=h).json()["total"] == 4
    both = client.get(f"/api/posts?series_id={sid}&status=PUBLISHED", headers=h).json()
    assert both["total"] == 0


def test_series_filter_foreign_or_missing_is_404(client: TestClient, setup: dict[str, Any]) -> None:
    sid = client.post("/api/series", json=_body(setup), headers=setup["h"]).json()["id"]
    for url, headers in [
        (f"/api/posts?series_id={sid}", setup["other_h"]),
        ("/api/posts?series_id=999", setup["h"]),
    ]:
        resp = client.get(url, headers=headers)
        assert (resp.status_code, resp.json()["error"]["code"]) == (404, "NOT_FOUND")
