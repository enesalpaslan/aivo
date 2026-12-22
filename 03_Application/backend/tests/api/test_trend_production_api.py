# ruff: noqa: F811 — `setup` fikstürü test_series_api modülünden paylaşılır
"""Fikirden üretime (FR-24, BR-01, BR-15; T24.5): proje, seri konusu, kullanım, bağlantılar."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.api.test_series_api import _body, setup  # noqa: F401

pytestmark = pytest.mark.req("FR-24")
PROJECT = {
    "target_platforms": ["YOUTUBE_SHORTS"],
    "language": "TR",
    "voice": "TR_FEMALE",
    "visual_style": "MINIMAL",
    "target_duration": 30,
}


@pytest.fixture
def report(client: TestClient, setup: dict[str, Any]) -> dict[str, Any]:
    client.app.state.adapters.clock = setup["clock"]  # type: ignore[attr-defined]
    client.app.state.jobs._clock = setup["clock"]  # type: ignore[attr-defined]
    rid = client.post("/api/trends", headers=setup["h"]).json()["id"]
    client.app.state.jobs.drain()  # type: ignore[attr-defined]
    detail: dict[str, Any] = client.get(f"/api/trends/{rid}", headers=setup["h"]).json()
    assert detail["status"] == "COMPLETED"
    return detail


def test_project_from_idea_uses_title_and_hook_and_counts_use(
    client: TestClient, setup: dict[str, Any], report: dict[str, Any]
) -> None:
    idea = report["ideas"][0]
    url = f"/api/trends/ideas/{idea['id']}/project"
    created = client.post(url, json=PROJECT, headers=setup["h"])
    assert created.status_code == 201, created.text
    project = created.json()
    assert project["topic"] == f"{idea['title']} — {idea['hook']}"
    assert project["status"] == "DRAFT" and project["trend_idea_id"] == idea["id"]
    again = client.post(url, json=PROJECT, headers=setup["h"]).json()  # birden çok kez
    fresh = client.get(f"/api/trends/{report['id']}", headers=setup["h"]).json()["ideas"][0]
    assert fresh["use_count"] == 2
    assert fresh["project_ids"] == [project["id"], again["id"]]


def test_project_from_idea_validates_like_new_project(
    client: TestClient, setup: dict[str, Any], report: dict[str, Any]
) -> None:
    url = f"/api/trends/ideas/{report['ideas'][0]['id']}/project"
    bad = client.post(url, json={**PROJECT, "target_duration": 99}, headers=setup["h"])
    assert bad.status_code == 400 and "target_duration" in bad.json()["error"]["fields"]


def test_idea_to_series_queue_with_br15(
    client: TestClient, setup: dict[str, Any], report: dict[str, Any]
) -> None:
    h = setup["h"]
    sid = client.post("/api/series", json=_body(setup), headers=h).json()["id"]
    idea = report["ideas"][0]
    url = f"/api/trends/ideas/{idea['id']}/series-topic"
    added = client.post(url, json={"series_id": sid}, headers=h)
    assert added.status_code == 201, added.text
    assert added.json()[-1]["text"] == f"{idea['title']} — {idea['hook']}"
    dup = client.post(url, json={"series_id": sid}, headers=h)
    assert dup.json()["error"]["code"] == "TOPIC_DUPLICATE"  # BR-15
    fresh = client.get(f"/api/trends/{report['id']}", headers=h).json()["ideas"][0]
    assert fresh["use_count"] == 1
    assert fresh["topics"] == [{"series_id": sid, "topic_id": added.json()[-1]["id"]}]


def test_other_users_idea_and_series_are_404(
    client: TestClient, setup: dict[str, Any], report: dict[str, Any]
) -> None:
    iid = report["ideas"][0]["id"]
    other = setup["other_h"]
    assert (
        client.post(f"/api/trends/ideas/{iid}/project", json=PROJECT, headers=other).status_code
        == 404
    )
    sid = client.post("/api/series", json=_body(setup), headers=setup["h"]).json()["id"]
    resp = client.post(
        f"/api/trends/ideas/{iid}/series-topic", json={"series_id": sid}, headers=other
    )
    assert resp.status_code == 404
