"""T11.1 — seri oluşturma, okuma, ayar güncelleme (FR-16a, c; BR-02, BR-14, BR-18; K-46)."""

from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.clock import FakeClock, get_clock
from app.enums import Platform, SeriesStatus
from app.models.brand_profile import BrandProfile
from app.models.series import Series
from app.models.social_account import SocialAccount
from tests.factories import add_user, auth_header

T0 = datetime(2027, 1, 10, 9, 0, tzinfo=UTC)
pytestmark = pytest.mark.req("FR-16")


def _factory(client: TestClient) -> sessionmaker[Session]:
    return client.app.state.session_factory  # type: ignore[attr-defined,no-any-return]


def _account(client: TestClient, uid: int, platform: Platform, pid: str) -> int:
    with _factory(client)() as s:
        account = SocialAccount(
            user_id=uid,
            platform=platform,
            platform_account_id=pid,
            handle="@modakahve",
            token_encrypted="v1:x",
            token_expires_at=T0 + timedelta(days=60),
            created_at=T0,
        )
        s.add(account)
        s.commit()
        return account.id


def _profile(client: TestClient, uid: int) -> None:
    with _factory(client)() as s:
        s.add(
            BrandProfile(
                user_id=uid,
                business_name="Moda Kahve",
                sector="FOOD_BEVERAGE",
                audience="Kadıköy kahve severler",
                tone="FRIENDLY",
                cta=None,
                banned_words=[],
                created_at=T0,
                updated_at=T0,
            )
        )
        s.commit()


@pytest.fixture
def setup(client: TestClient) -> dict[str, Any]:
    clock = FakeClock(T0)
    client.app.dependency_overrides[get_clock] = lambda: clock  # type: ignore[attr-defined]
    uid = add_user(client, "elif@kahveci.test")
    _profile(client, uid)
    other = add_user(client, "baska@isletme.test")
    return {
        "h": auth_header(client, "elif@kahveci.test"),
        "uid": uid,
        "clock": clock,
        "ig": _account(client, uid, Platform.INSTAGRAM_REELS, "ig-1"),
        "yt": _account(client, uid, Platform.YOUTUBE_SHORTS, "yt-1"),
        "foreign": _account(client, other, Platform.TIKTOK, "tt-9"),
        "other_h": auth_header(client, "baska@isletme.test"),
        "other_uid": other,
    }


def _body(setup: dict[str, Any], **over: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "name": "Demleme ipuçları",
        "pillar": "Kahve demleme ipuçları",
        "social_account_id": setup["ig"],
        "days": ["FRI", "TUE"],
        "time": "18:00",
        "language": "TR",
        "voice": "TR_FEMALE",
        "visual_style": "MINIMAL",
        "target_duration": 45,
    }
    body.update(over)
    return body


def _create(client: TestClient, setup: dict[str, Any], **over: Any) -> Any:
    return client.post("/api/series", json=_body(setup, **over), headers=setup["h"])


def test_create_is_paused_with_default_manual_approval(
    client: TestClient, setup: dict[str, Any]
) -> None:
    """AC-13.1 (ilk kısım): seri Duraklatıldı oluşur; onay modu varsayılanı MANUAL_APPROVAL."""
    resp = _create(client, setup, name="  Demleme ipuçları  ")
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data == {
        "id": data["id"],
        "name": "Demleme ipuçları",
        "pillar": "Kahve demleme ipuçları",
        "social_account_id": setup["ig"],
        "platform": "INSTAGRAM_REELS",
        "account_handle": "@modakahve",
        "days": ["TUE", "FRI"],
        "time": "18:00",
        "language": "TR",
        "voice": "TR_FEMALE",
        "visual_style": "MINIMAL",
        "target_duration": 45,
        "approval_mode": "MANUAL_APPROVAL",
        "status": "PAUSED",
        "pause_reason": None,
        "created_at": "2027-01-10T09:00:00Z",
        "updated_at": "2027-01-10T09:00:00Z",
    }


def test_auto_publish_can_be_chosen(client: TestClient, setup: dict[str, Any]) -> None:
    assert _create(client, setup, approval_mode="AUTO_PUBLISH").json()["approval_mode"] == (
        "AUTO_PUBLISH"
    )


@pytest.mark.req("BR-02")
def test_duration_uses_account_platform(client: TestClient, setup: dict[str, Any]) -> None:
    """Hedef platform hesabın platformu: YouTube'da 61 sn reddedilir, Instagram'da kabul."""
    bad = _create(client, setup, social_account_id=setup["yt"], target_duration=61)
    assert bad.status_code == 400
    assert bad.json()["error"]["fields"] == {"target_duration": "VALIDATION_ERROR"}
    assert _create(client, setup, target_duration=61).status_code == 201


@pytest.mark.parametrize("account", ["foreign", "missing", "text"])
def test_account_must_be_own(client: TestClient, setup: dict[str, Any], account: str) -> None:
    value = {"foreign": setup["foreign"], "missing": 999, "text": str(setup["ig"])}[account]
    resp = _create(client, setup, social_account_id=value)
    assert resp.status_code == 400
    assert resp.json()["error"]["fields"] == {"social_account_id": "VALIDATION_ERROR"}


@pytest.mark.req("BR-14", "BR-18")
def test_invalid_input_lists_all_fields_and_saves_nothing(
    client: TestClient, setup: dict[str, Any]
) -> None:
    resp = _create(client, setup, days=[], time="18.00", voice="EN_MALE", approval_mode=None)
    assert resp.status_code == 400
    assert resp.json()["error"]["fields"] == {
        "days": "VALIDATION_ERROR",
        "time": "VALIDATION_ERROR",
        "voice": "VALIDATION_ERROR",
        "approval_mode": "VALIDATION_ERROR",
    }
    assert client.get("/api/series", headers=setup["h"]).json() == []


@pytest.mark.req("FR-15")
def test_brand_profile_required(client: TestClient, setup: dict[str, Any]) -> None:
    body = _body(setup, social_account_id=setup["foreign"])
    resp = client.post("/api/series", json=body, headers=setup["other_h"])
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "BRAND_PROFILE_REQUIRED"


def test_list_and_read_only_own(client: TestClient, setup: dict[str, Any]) -> None:
    first = _create(client, setup).json()["id"]
    second = _create(client, setup, name="Tatlılar").json()["id"]
    names = [s["name"] for s in client.get("/api/series", headers=setup["h"]).json()]
    assert names == ["Tatlılar", "Demleme ipuçları"]
    assert client.get(f"/api/series/{first}", headers=setup["h"]).json()["id"] == first
    assert client.get(f"/api/series/{second}", headers=setup["other_h"]).status_code == 404
    assert client.get("/api/series", headers=setup["other_h"]).json() == []
    assert client.get("/api/series/999", headers=setup["h"]).status_code == 404


def test_patch_partial_update_when_paused(client: TestClient, setup: dict[str, Any]) -> None:
    sid = _create(client, setup).json()["id"]
    setup["clock"].advance(timedelta(minutes=5))
    resp = client.patch(
        f"/api/series/{sid}", json={"time": "19:00", "days": ["SUN", "MON"]}, headers=setup["h"]
    )
    assert resp.status_code == 200, resp.text
    data = resp.json()
    assert (data["time"], data["days"], data["name"]) == (
        "19:00",
        ["MON", "SUN"],
        "Demleme ipuçları",
    )
    assert data["updated_at"] == "2027-01-10T09:05:00Z"
    assert data["created_at"] == "2027-01-10T09:00:00Z"


@pytest.mark.req("BR-02")
def test_patch_revalidates_merged_values(client: TestClient, setup: dict[str, Any]) -> None:
    """Hesap YouTube'a değişirse mevcut 90 sn süre artık geçersizdir."""
    sid = _create(client, setup, target_duration=90).json()["id"]
    resp = client.patch(
        f"/api/series/{sid}", json={"social_account_id": setup["yt"]}, headers=setup["h"]
    )
    assert resp.status_code == 400
    assert resp.json()["error"]["fields"] == {"target_duration": "VALIDATION_ERROR"}
    ok = client.patch(
        f"/api/series/{sid}",
        json={"social_account_id": setup["yt"], "target_duration": 60},
        headers=setup["h"],
    )
    assert ok.json()["platform"] == "YOUTUBE_SHORTS"


@pytest.mark.parametrize("status", [SeriesStatus.ACTIVE, SeriesStatus.STOPPED])
def test_patch_rejected_unless_paused(
    client: TestClient, setup: dict[str, Any], status: SeriesStatus
) -> None:
    """AC-13.4: Aktif seride saat değişikliği SERIES_STATE_INVALID; seri değişmez."""
    sid = _create(client, setup).json()["id"]
    with _factory(client)() as s:
        s.get_one(Series, sid).status = status
        s.commit()
    resp = client.patch(f"/api/series/{sid}", json={"time": "25:00"}, headers=setup["h"])
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "SERIES_STATE_INVALID"
    assert client.get(f"/api/series/{sid}", headers=setup["h"]).json()["time"] == "18:00"


def test_patch_others_series_is_404(client: TestClient, setup: dict[str, Any]) -> None:
    sid = _create(client, setup).json()["id"]
    resp = client.patch(f"/api/series/{sid}", json={"time": "19:00"}, headers=setup["other_h"])
    assert resp.status_code == 404


def test_removed_account_shows_no_platform(client: TestClient, setup: dict[str, Any]) -> None:
    sid = _create(client, setup).json()["id"]
    with _factory(client)() as s:
        s.get_one(Series, sid).social_account_id = None
        s.commit()
    data = client.get(f"/api/series/{sid}", headers=setup["h"]).json()
    assert (data["social_account_id"], data["platform"], data["account_handle"]) == (
        None,
        None,
        None,
    )
