# ruff: noqa: F811 — `setup` fikstürü test_series_api modülünden paylaşılır
"""T11.2 — seri aktifleştir / duraklat / durdur (FR-16b, d, e; Şekil 4; BR-14; FR-04d; K-47)."""

from datetime import timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.enums import NotificationType, PauseReason, Plan, SeriesStatus, TopicStatus
from app.models.notification import Notification
from app.models.series import Series, SeriesTopic
from app.models.social_account import SocialAccount
from app.models.user import User
from app.services import series as series_service
from tests.api.test_series_api import T0, _body, _factory, setup  # noqa: F401

pytestmark = pytest.mark.req("FR-16")


def _new(client: TestClient, setup: dict[str, Any], topics: int = 1, **over: Any) -> int:
    resp = client.post("/api/series", json=_body(setup, **over), headers=setup["h"])
    assert resp.status_code == 201, resp.text
    sid: int = resp.json()["id"]
    with _factory(client)() as s:
        for i in range(topics):
            s.add(
                SeriesTopic(
                    series_id=sid,
                    text=f"Konu numarası {i}",
                    position=i,
                    status=TopicStatus.QUEUED,
                    created_at=T0,
                )
            )
        s.commit()
    return sid


def _act(client: TestClient, setup: dict[str, Any], sid: int, action: str) -> Any:
    return client.post(f"/api/series/{sid}/{action}", headers=setup["h"])


def _code(resp: Any) -> str:
    return resp.json()["error"]["code"]  # type: ignore[no-any-return]


def _status(client: TestClient, setup: dict[str, Any], sid: int) -> str:
    return client.get(f"/api/series/{sid}", headers=setup["h"]).json()["status"]  # type: ignore[no-any-return]


def _plan(client: TestClient, uid: int, plan: Plan) -> None:
    with _factory(client)() as s:
        s.get_one(User, uid).plan = plan
        s.commit()


def test_activate_pause_cycle(client: TestClient, setup: dict[str, Any]) -> None:
    """AC-13.1: PAUSED → ACTIVE; kullanıcı duraklatır → PAUSED (neden boş) → yeniden ACTIVE."""
    sid = _new(client, setup)
    resp = _act(client, setup, sid, "activate")
    assert resp.status_code == 200
    assert (resp.json()["status"], resp.json()["pause_reason"]) == ("ACTIVE", None)
    paused = _act(client, setup, sid, "pause").json()
    assert (paused["status"], paused["pause_reason"]) == ("PAUSED", None)
    assert _act(client, setup, sid, "activate").json()["status"] == "ACTIVE"


def test_queue_empty(client: TestClient, setup: dict[str, Any]) -> None:
    """AC-13.2: kuyruk boş → QUEUE_EMPTY, seri PAUSED kalır. Yalnızca QUEUED konu sayılır."""
    sid = _new(client, setup, topics=0)
    with _factory(client)() as s:
        for st in (TopicStatus.IN_PROGRESS, TopicStatus.PUBLISHED, TopicStatus.REMOVED):
            s.add(
                SeriesTopic(
                    series_id=sid, text="Eski konu metni", position=0, status=st, created_at=T0
                )
            )
        s.commit()
    resp = _act(client, setup, sid, "activate")
    assert (resp.status_code, _code(resp)) == (409, "QUEUE_EMPTY")
    assert _status(client, setup, sid) == "PAUSED"


@pytest.mark.req("FR-04")
@pytest.mark.parametrize("case", ["expired", "removed"])
def test_account_not_available(client: TestClient, setup: dict[str, Any], case: str) -> None:
    sid = _new(client, setup)
    with _factory(client)() as s:
        if case == "expired":
            s.get_one(SocialAccount, setup["ig"]).token_expires_at = T0 - timedelta(seconds=1)
        else:
            s.get_one(Series, sid).social_account_id = None
        s.commit()
    resp = _act(client, setup, sid, "activate")
    assert (resp.status_code, _code(resp)) == (409, "ACCOUNT_NOT_AVAILABLE")


def test_account_expiring_exactly_now_is_still_active(
    client: TestClient, setup: dict[str, Any]
) -> None:
    sid = _new(client, setup)
    with _factory(client)() as s:
        s.get_one(SocialAccount, setup["ig"]).token_expires_at = T0
        s.commit()
    assert _act(client, setup, sid, "activate").status_code == 200


@pytest.mark.req("BR-14")
@pytest.mark.parametrize(("plan", "limit"), [(Plan.FREE, 1), (Plan.PRO, 5)])
def test_active_series_limit(
    client: TestClient, setup: dict[str, Any], plan: Plan, limit: int
) -> None:
    """AC-13.3: Free 1, Pro 5 aktif seri; limit+1. aktifleştirme SERIES_LIMIT_EXCEEDED."""
    _plan(client, setup["uid"], plan)
    days = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]
    ids = [_new(client, setup, days=[days[i]]) for i in range(limit + 1)]
    for sid in ids[:limit]:
        assert _act(client, setup, sid, "activate").status_code == 200
    resp = _act(client, setup, ids[limit], "activate")
    assert (resp.status_code, _code(resp)) == (409, "SERIES_LIMIT_EXCEEDED")
    _act(client, setup, ids[0], "pause")
    assert _act(client, setup, ids[limit], "activate").status_code == 200


@pytest.mark.req("BR-14")
def test_schedule_conflict_same_account(client: TestClient, setup: dict[str, Any]) -> None:
    """AC-13.5: Pro, aynı hesap, Salı 18:00 aktif; Salı 18:30 → SCHEDULE_CONFLICT; 19:00 → kabul."""
    _plan(client, setup["uid"], Plan.PRO)
    first = _new(client, setup, days=["TUE"], time="18:00")
    assert _act(client, setup, first, "activate").status_code == 200
    second = _new(client, setup, days=["TUE", "FRI"], time="18:30")
    resp = _act(client, setup, second, "activate")
    assert (resp.status_code, _code(resp)) == (409, "SCHEDULE_CONFLICT")
    assert _status(client, setup, second) == "PAUSED"
    client.patch(f"/api/series/{second}", json={"time": "19:00"}, headers=setup["h"])
    assert _act(client, setup, second, "activate").status_code == 200


def test_no_conflict_for_other_account_or_paused_series(
    client: TestClient, setup: dict[str, Any]
) -> None:
    _plan(client, setup["uid"], Plan.PRO)
    first = _new(client, setup, days=["TUE"], time="18:00")
    _act(client, setup, first, "activate")
    paused = _new(client, setup, days=["TUE"], time="18:10")  # aktif değil
    other_account = _new(
        client, setup, days=["TUE"], time="18:20", social_account_id=setup["yt"], target_duration=45
    )
    assert _act(client, setup, other_account, "activate").status_code == 200
    assert _status(client, setup, paused) == "PAUSED"


def test_check_order(client: TestClient, setup: dict[str, Any]) -> None:
    """Tüm koşullar bozukken ilk kontrol (kuyruk) döner; düzeltildikçe sıradaki görünür."""
    first = _new(client, setup, days=["TUE"], time="18:00")
    _act(client, setup, first, "activate")  # Free limit dolu + aynı hesap çakışması
    sid = _new(client, setup, topics=0, days=["TUE"], time="18:10")
    with _factory(client)() as s:
        s.get_one(Series, sid).social_account_id = None
        s.commit()
    assert _code(_act(client, setup, sid, "activate")) == "QUEUE_EMPTY"
    with _factory(client)() as s:
        s.add(
            SeriesTopic(
                series_id=sid,
                text="Yeni konu metni",
                position=0,
                status=TopicStatus.QUEUED,
                created_at=T0,
            )
        )
        s.commit()
    assert _code(_act(client, setup, sid, "activate")) == "ACCOUNT_NOT_AVAILABLE"
    with _factory(client)() as s:
        s.get_one(Series, sid).social_account_id = setup["ig"]
        s.commit()
    assert _code(_act(client, setup, sid, "activate")) == "SERIES_LIMIT_EXCEEDED"
    _plan(client, setup["uid"], Plan.PRO)
    assert _code(_act(client, setup, sid, "activate")) == "SCHEDULE_CONFLICT"


@pytest.mark.parametrize(
    ("start", "action"),
    [
        ("ACTIVE", "activate"),
        ("PAUSED", "pause"),
        ("STOPPED", "activate"),
        ("STOPPED", "pause"),
        ("STOPPED", "stop"),
    ],
)
def test_invalid_transitions(
    client: TestClient, setup: dict[str, Any], start: str, action: str
) -> None:
    """Şekil 4: STOPPED geri dönmez; aynı duruma geçiş SERIES_STATE_INVALID."""
    sid = _new(client, setup)
    with _factory(client)() as s:
        s.get_one(Series, sid).status = SeriesStatus(start)
        s.commit()
    resp = _act(client, setup, sid, action)
    assert (resp.status_code, _code(resp)) == (409, "SERIES_STATE_INVALID")
    assert _status(client, setup, sid) == start


@pytest.mark.parametrize("start", ["PAUSED", "ACTIVE"])
def test_stop_runs_hooks_and_is_final(
    client: TestClient, setup: dict[str, Any], start: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """FR-16d: durdurma kancaları (yayın iptali T12'de bağlanır) çağrılır; ayarlar kilitlenir."""
    seen: list[int] = []
    monkeypatch.setattr(series_service, "STOP_HOOKS", [lambda s, c, ser: seen.append(ser.id)])
    sid = _new(client, setup)
    if start == "ACTIVE":
        _act(client, setup, sid, "activate")
    resp = _act(client, setup, sid, "stop")
    assert (resp.status_code, resp.json()["status"]) == (200, "STOPPED")
    assert seen == [sid]
    patch = client.patch(f"/api/series/{sid}", json={"time": "19:00"}, headers=setup["h"])
    assert _code(patch) == "SERIES_STATE_INVALID"


def test_state_actions_on_others_series_404(client: TestClient, setup: dict[str, Any]) -> None:
    sid = _new(client, setup)
    for action in ("activate", "pause", "stop"):
        resp = client.post(f"/api/series/{sid}/{action}", headers=setup["other_h"])
        assert resp.status_code == 404


@pytest.mark.req("FR-04", "FR-13")
def test_removing_account_pauses_active_series_with_reason(
    client: TestClient, setup: dict[str, Any]
) -> None:
    """FR-04d: hesabı kullanan ACTIVE seri PAUSED (ACCOUNT_NOT_AVAILABLE) + bildirim; kendiliğinden
    dönmez. Zaten PAUSED seri ve başka hesabın serisi etkilenmez (K-47)."""
    _plan(client, setup["uid"], Plan.PRO)
    active = _new(client, setup, days=["TUE"])
    _act(client, setup, active, "activate")
    paused = _new(client, setup, days=["WED"])
    other = _new(client, setup, days=["THU"], social_account_id=setup["yt"])
    _act(client, setup, other, "activate")
    assert (
        client.delete(f"/api/social-accounts/{setup['ig']}", headers=setup["h"]).status_code == 204
    )
    data = client.get(f"/api/series/{active}", headers=setup["h"]).json()
    assert (data["status"], data["pause_reason"], data["social_account_id"]) == (
        "PAUSED",
        "ACCOUNT_NOT_AVAILABLE",
        None,
    )
    assert _status(client, setup, paused) == "PAUSED"
    assert _status(client, setup, other) == "ACTIVE"
    with _factory(client)() as s:
        notes = [(n.type, n.related_id) for n in s.scalars(select(Notification))]
    assert notes == [(NotificationType.SERIES_PAUSED_BY_SYSTEM, active)]
    resp = _act(client, setup, active, "activate")
    assert _code(resp) == "ACCOUNT_NOT_AVAILABLE"


def test_reactivation_clears_pause_reason(client: TestClient, setup: dict[str, Any]) -> None:
    sid = _new(client, setup)
    _act(client, setup, sid, "activate")
    with _factory(client)() as s:
        series_service.system_pause(
            s, setup["clock"], s.get_one(Series, sid), PauseReason.QUOTA_EXCEEDED
        )
        s.commit()
    assert (
        client.get(f"/api/series/{sid}", headers=setup["h"]).json()["pause_reason"]
        == "QUOTA_EXCEEDED"
    )
    assert _act(client, setup, sid, "activate").json()["pause_reason"] is None
