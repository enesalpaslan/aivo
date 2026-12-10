"""T3.1 — GET/PUT /api/brand-profile (FR-15a, BR-12)."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.factories import add_user, auth_header

URL = "/api/brand-profile"
MODA: dict[str, Any] = {
    "business_name": "Moda Kahve",
    "sector": "FOOD_BEVERAGE",
    "audience": "Kadıköy'de yaşayan ve çalışan 20–40 yaş kahve severler",
    "tone": "FRIENDLY",
    "cta": "Siparişler için profildeki linke tıklayın",
    "banned_words": ["ucuz"],
}


@pytest.fixture
def elif_(client: TestClient) -> dict[str, str]:
    add_user(client, "elif@kahveci.test")
    return auth_header(client, "elif@kahveci.test")


@pytest.mark.req("FR-15")
def test_new_account_has_no_profile(client: TestClient, elif_: dict[str, str]) -> None:
    resp = client.get(URL, headers=elif_)
    assert resp.status_code == 200
    assert resp.json() is None


@pytest.mark.req("FR-15", "BR-12")
def test_create_then_read_profile(client: TestClient, elif_: dict[str, str]) -> None:
    resp = client.put(URL, json=MODA, headers=elif_)
    assert resp.status_code == 200
    assert resp.json() == MODA
    assert client.get(URL, headers=elif_).json() == MODA


@pytest.mark.req("FR-15")
def test_update_keeps_single_profile(client: TestClient, elif_: dict[str, str]) -> None:
    client.put(URL, json=MODA, headers=elif_)
    changed = {**MODA, "tone": "INFORMATIVE", "cta": None, "banned_words": []}
    resp = client.put(URL, json=changed, headers=elif_)
    assert resp.json() == {**changed, "cta": None}
    assert client.get(URL, headers=elif_).json()["tone"] == "INFORMATIVE"


@pytest.mark.req("FR-15", "BR-12")
def test_values_are_trimmed_and_empty_cta_is_null(
    client: TestClient, elif_: dict[str, str]
) -> None:
    resp = client.put(
        URL,
        json={**MODA, "business_name": "  Moda Kahve ", "cta": "   ", "banned_words": [" ucuz "]},
        headers=elif_,
    )
    body = resp.json()
    assert (body["business_name"], body["cta"], body["banned_words"]) == (
        "Moda Kahve",
        None,
        ["ucuz"],
    )


@pytest.mark.req("BR-12")
@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"business_name": "M"}, "business_name"),  # AC-12.3
        ({"banned_words": ["taze kahve"]}, "banned_words"),  # AC-12.3
        ({"audience": "k" * 301}, "audience"),
        ({"sector": "KAFE"}, "sector"),
    ],
)
def test_invalid_profile_rejected_and_not_saved(
    client: TestClient, elif_: dict[str, str], changes: dict[str, Any], field: str
) -> None:
    resp = client.put(URL, json={**MODA, **changes}, headers=elif_)
    assert resp.status_code == 400
    err = resp.json()["error"]
    assert err["code"] == "VALIDATION_ERROR"
    assert field in err["fields"]
    assert client.get(URL, headers=elif_).json() is None


@pytest.mark.req("BR-12")
def test_two_char_name_accepted(client: TestClient, elif_: dict[str, str]) -> None:
    assert client.put(URL, json={**MODA, "business_name": "MK"}, headers=elif_).status_code == 200


@pytest.mark.req("FR-15")
def test_optional_fields_may_be_omitted(client: TestClient, elif_: dict[str, str]) -> None:
    body = {k: v for k, v in MODA.items() if k not in ("cta", "banned_words")}
    resp = client.put(URL, json=body, headers=elif_)
    assert resp.status_code == 200
    assert (resp.json()["cta"], resp.json()["banned_words"]) == (None, [])


@pytest.mark.req("FR-15")
def test_missing_required_field(client: TestClient, elif_: dict[str, str]) -> None:
    body = {k: v for k, v in MODA.items() if k != "audience"}
    resp = client.put(URL, json=body, headers=elif_)
    assert resp.status_code == 400
    assert resp.json()["error"]["fields"] == {"audience": "VALIDATION_ERROR"}


@pytest.mark.req("FR-15", "NFR-04")
def test_profiles_are_per_account(client: TestClient, elif_: dict[str, str]) -> None:
    client.put(URL, json=MODA, headers=elif_)
    add_user(client, "ayse@butik.test")
    other = auth_header(client, "ayse@butik.test")
    assert client.get(URL, headers=other).json() is None
    client.put(URL, json={**MODA, "business_name": "Ayşe Butik", "sector": "RETAIL"}, headers=other)
    assert client.get(URL, headers=elif_).json()["business_name"] == "Moda Kahve"
