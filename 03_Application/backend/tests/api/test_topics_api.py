# ruff: noqa: F811 — `setup` fikstürü test_series_api modülünden paylaşılır
"""T11.3 — konu kuyruğu uçları (FR-17a, BR-15; K-48)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.enums import SeriesStatus
from app.models.series import Series
from tests.api.test_series_api import _body, _factory, setup  # noqa: F401

pytestmark = pytest.mark.req("FR-17")


@pytest.fixture
def sid(client: TestClient, setup: dict[str, Any]) -> int:
    resp = client.post("/api/series", json=_body(setup), headers=setup["h"])
    return resp.json()["id"]  # type: ignore[no-any-return]


def _url(sid: int, topic: int | None = None) -> str:
    return f"/api/series/{sid}/topics" + (f"/{topic}" if topic else "")


def test_add_list_move_remove(client: TestClient, setup: dict[str, Any], sid: int) -> None:
    h = setup["h"]
    assert client.get(_url(sid), headers=h).json() == []
    for text in ("Öğütme inceliği", "Su sıcaklığı rehberi", "V60 ile filtre kahve"):
        resp = client.post(_url(sid), json={"text": text}, headers=h)
        assert resp.status_code == 201
    rows = resp.json()
    assert [(r["position"], r["text"], r["status"]) for r in rows] == [
        (1, "Öğütme inceliği", "QUEUED"),
        (2, "Su sıcaklığı rehberi", "QUEUED"),
        (3, "V60 ile filtre kahve", "QUEUED"),
    ]
    third = rows[2]["id"]
    moved = client.patch(_url(sid, third), json={"position": 1}, headers=h).json()
    assert [r["text"] for r in moved] == [
        "V60 ile filtre kahve",
        "Öğütme inceliği",
        "Su sıcaklığı rehberi",
    ]
    left = client.delete(_url(sid, moved[1]["id"]), headers=h)
    assert left.status_code == 200
    assert [(r["position"], r["text"]) for r in left.json()] == [
        (1, "V60 ile filtre kahve"),
        (2, "Su sıcaklığı rehberi"),
    ]
    assert client.get(_url(sid), headers=h).json() == left.json()


@pytest.mark.req("BR-15")
def test_errors(client: TestClient, setup: dict[str, Any], sid: int) -> None:
    h = setup["h"]
    tid = client.post(_url(sid), json={"text": "V60 ile filtre kahve"}, headers=h).json()[0]["id"]
    dup = client.post(
        _url(sid), json={"text": " v60 İLE filtre kahve".replace("İ", "i")}, headers=h
    )
    assert (dup.status_code, dup.json()["error"]["code"]) == (409, "TOPIC_DUPLICATE")
    short = client.post(_url(sid), json={"text": "kısa"}, headers=h)
    assert short.json()["error"]["fields"] == {"text": "VALIDATION_ERROR"}
    bad_pos = client.patch(_url(sid, tid), json={"position": 2}, headers=h)
    assert bad_pos.json()["error"]["fields"] == {"position": "VALIDATION_ERROR"}
    assert client.delete(_url(sid, 999), headers=h).status_code == 404


def test_stopped_series(client: TestClient, setup: dict[str, Any], sid: int) -> None:
    with _factory(client)() as s:
        s.get_one(Series, sid).status = SeriesStatus.STOPPED
        s.commit()
    resp = client.post(_url(sid), json={"text": "V60 ile filtre kahve"}, headers=setup["h"])
    assert (resp.status_code, resp.json()["error"]["code"]) == (409, "SERIES_STATE_INVALID")


def test_others_series_is_404(client: TestClient, setup: dict[str, Any], sid: int) -> None:
    oh = setup["other_h"]
    assert client.get(_url(sid), headers=oh).status_code == 404
    assert (
        client.post(_url(sid), json={"text": "V60 ile filtre kahve"}, headers=oh).status_code == 404
    )
    tid = client.post(_url(sid), json={"text": "V60 ile filtre kahve"}, headers=setup["h"]).json()[
        0
    ]["id"]
    assert client.patch(_url(sid, tid), json={"position": 1}, headers=oh).status_code == 404
    assert client.delete(_url(sid, tid), headers=oh).status_code == 404


def test_in_progress_topic_listed_first_without_position(
    client: TestClient, setup: dict[str, Any], sid: int
) -> None:
    from app.services import topics

    h = setup["h"]
    client.post(_url(sid), json={"text": "Öğütme inceliği"}, headers=h)
    client.post(_url(sid), json={"text": "Su sıcaklığı rehberi"}, headers=h)
    with _factory(client)() as s:
        topics.take_head(s, sid)
        s.commit()
    rows = client.get(_url(sid), headers=h).json()
    assert [(r["status"], r["position"]) for r in rows] == [("IN_PROGRESS", None), ("QUEUED", 1)]
    blocked = client.delete(_url(sid, rows[0]["id"]), headers=h)
    assert blocked.json()["error"]["code"] == "TOPIC_STATE_INVALID"


@pytest.mark.req("FR-15")
def test_suggest_endpoint(client: TestClient, setup: dict[str, Any], sid: int) -> None:
    from app.adapters.base import AdapterKind
    from app.config import TextFault

    h = setup["h"]
    client.post(_url(sid), json={"text": "V60 ile filtre kahve"}, headers=h)
    resp = client.post(f"/api/series/{sid}/topics/suggest", headers=h)
    assert resp.status_code == 200
    found = resp.json()["suggestions"]
    assert len(found) == 5 and len(set(found)) == 5
    assert all(f != "V60 ile filtre kahve" for f in found)
    assert len(client.get(_url(sid), headers=h).json()) == 1  # kuyruğa eklenmedi
    chosen = client.post(_url(sid), json={"text": found[1]}, headers=h).json()
    assert [r["text"] for r in chosen] == ["V60 ile filtre kahve", found[1]]
    client.app.state.adapters.faults.set_text(AdapterKind.TOPIC, TextFault.SERVER_ERROR)  # type: ignore[attr-defined]
    down = client.post(f"/api/series/{sid}/topics/suggest", headers=h)
    assert (down.status_code, down.json()["error"]["code"]) == (503, "AI_SERVICE_UNAVAILABLE")
    other = client.post(f"/api/series/{sid}/topics/suggest", headers=setup["other_h"])
    assert other.status_code == 409  # başka hesabın marka profili yok → önce profil kontrolü
