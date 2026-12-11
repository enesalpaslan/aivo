"""NFR-05b, d: SQL enjeksiyonu yükleri ve adaptör hata enjeksiyonu (T16.4).

(c) beklenmeyen hatada temiz 500 `INTERNAL_ERROR`: `tests/api/test_error_handlers.py`.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.adapters.base import AdapterKind
from app.config import TextFault
from app.db import Base
from app.enums import Platform
from tests.api.test_projects_create import BODY
from tests.api.test_projects_script import _faults, _login
from tests.api.test_series_api import _account

pytestmark = pytest.mark.req("NFR-05")

SQLI = [
    "' OR '1'='1",
    "' OR 1=1 --",
    "'; DROP TABLE users; --",
    '" OR ""="',
    "1; SELECT * FROM users",
    "' UNION SELECT email, password_hash FROM users --",
    "admin'--",
    "' AND SLEEP(5) --",
    "') OR ('a'='a",
    "%' OR 1=1; --",
    "1' AND (SELECT COUNT(*) FROM sqlite_master) > 0 --",
    "Robert'); DELETE FROM series; --",
]
ALLOWED = {200, 201, 400, 401, 404, 409}


def series_body(account_id: int) -> dict[str, Any]:
    return {
        "name": "Demleme",
        "pillar": "Kahve demleme ipuçları",
        "social_account_id": account_id,
        "days": ["TUE"],
        "time": "18:00",
        "language": "TR",
        "voice": "TR_FEMALE",
        "visual_style": "MINIMAL",
        "target_duration": 30,
        "approval_mode": "MANUAL_APPROVAL",
    }


def _counts(client: TestClient) -> dict[str, int]:
    with client.app.state.session_factory() as s:  # type: ignore[attr-defined]
        return {
            t.name: int(s.scalar(select(func.count()).select_from(t)) or 0)
            for t in Base.metadata.sorted_tables
            if t.name not in {"auth_sessions", "notifications", "jobs"}
        }


@pytest.fixture
def two_users(client: TestClient) -> tuple[dict[str, str], dict[str, str]]:
    victim = _login(client, "kurban@isletme.test")
    project = client.post("/api/projects", json=BODY, headers=victim)
    assert project.status_code == 201
    return _login(client, "elif@kahveci.test"), victim


def _requests(payload: str) -> list[tuple[str, str, Any]]:
    """Her metin alanı ve sorgu parametresi için yük taşıyan istekler."""
    return [
        ("POST", "/api/auth/login", {"email": payload, "password": payload}),
        ("POST", "/api/auth/register", {"email": payload, "password": "GucluParola1"}),
        (
            "PUT",
            "/api/brand-profile",
            {
                "business_name": payload[:80],
                "sector": "FOOD_BEVERAGE",
                "audience": payload,
                "tone": "FRIENDLY",
                "cta": payload[:80],
                "banned_words": [payload[:30]],
            },
        ),
        ("POST", "/api/projects", {**BODY, "topic": f"Konu {payload}"}),
        ("GET", f"/api/projects?status={payload}", None),
        ("GET", f"/api/posts?status={payload}&platform={payload}", None),
        ("GET", f"/api/projects/{payload}", None),
        ("POST", "/api/series", {**series_body(1), "name": payload[:80], "pillar": payload}),
    ]


@pytest.mark.parametrize("payload", SQLI)
def test_sql_injection_payloads(
    client: TestClient, two_users: tuple[dict[str, str], dict[str, str]], payload: str
) -> None:
    """(b) Veritabanı hatası (500) yok; tablolar bozulmaz; başka hesabın verisi sızmaz;
    kabul edilen metin olduğu gibi (parametreli sorgu) saklanır."""
    attacker, victim = two_users
    before = _counts(client)
    statuses: dict[str, int] = {}
    for method, url, body in _requests(payload):
        resp = client.request(method, url, json=body, headers=attacker)
        statuses[f"{method} {url.split('?')[0]}"] = resp.status_code
        assert resp.status_code in ALLOWED, (url, resp.status_code, resp.text)
        assert "kurban@isletme.test" not in resp.text
        assert "$2b$" not in resp.text  # parola özeti sızmaz
        for marker in ("OperationalError", "sqlite3.", "Traceback", "SQL:"):
            assert marker not in resp.text  # veritabanı hatası/SQL dışarı çıkmaz
    after = _counts(client)
    assert after["users"] == before["users"]  # kayıt e-posta doğrulamasından geçmez
    assert after["series"] == before["series"]
    assert after["video_projects"] in {before["video_projects"], before["video_projects"] + 1}
    # Kabul edildiyse metin aynen saklanır (yük çalıştırılmaz)
    if statuses["PUT /api/brand-profile"] == 200:
        profile = client.get("/api/brand-profile", headers=attacker).json()
        assert profile["audience"] == payload.strip()
    mine = client.get("/api/projects", headers=attacker).json()["items"]
    assert all(p["topic"] != BODY["topic"].strip() for p in mine)  # kurbanın projesi yok
    # Kurbanın verisi yerinde ve kendisine açık
    theirs = client.get("/api/projects", headers=victim).json()
    assert theirs["total"] == 1


def test_injected_text_is_stored_verbatim(client: TestClient) -> None:
    h = _login(client, "elif@kahveci.test")
    topic = "Konu '; DROP TABLE users; --"
    created = client.post("/api/projects", json={**BODY, "topic": topic}, headers=h)
    assert created.status_code == 201
    got = client.get(f"/api/projects/{created.json()['id']}", headers=h).json()
    assert got["topic"] == topic
    assert client.get("/api/health").json() == {"status": "ok"}


# --- (d) adaptör hata enjeksiyonu: tanımlı kod + uygulama yanıt vermeye devam eder ----

EXPECTED = {
    TextFault.TIMEOUT: (503, "AI_SERVICE_UNAVAILABLE"),
    TextFault.SERVER_ERROR: (503, "AI_SERVICE_UNAVAILABLE"),
    TextFault.INVALID_OUTPUT: (502, "AI_INVALID_OUTPUT"),
}


def _ai_call(client: TestClient, h: dict[str, str], kind: AdapterKind) -> Any:
    """Adaptörü kullanan uç noktayı hazırlar ve döndürür (çağrılabilir)."""
    project = client.post("/api/projects", json=BODY, headers=h).json()
    if kind is AdapterKind.SCRIPT:
        return lambda: client.post(f"/api/projects/{project['id']}/script", headers=h)
    assert client.post(f"/api/projects/{project['id']}/script", headers=h).status_code == 200
    if kind is AdapterKind.CAPTION:
        return lambda: client.post(f"/api/projects/{project['id']}/captions/generate", headers=h)
    uid = client.get("/api/auth/me", headers=h).json()["id"]
    account = _account(client, uid, Platform.INSTAGRAM_REELS, "ig-1")
    series = client.post("/api/series", json=series_body(account), headers=h).json()
    return lambda: client.post(f"/api/series/{series['id']}/topics/suggest", headers=h)


@pytest.mark.parametrize("fault", list(EXPECTED))
@pytest.mark.parametrize("kind", [AdapterKind.SCRIPT, AdapterKind.CAPTION, AdapterKind.TOPIC])
def test_text_adapter_faults(client: TestClient, kind: AdapterKind, fault: TextFault) -> None:
    h = _login(client, "elif@kahveci.test")
    call = _ai_call(client, h, kind)
    _faults(client).set_text(kind, fault)
    resp = call()
    if (kind, fault) == (AdapterKind.TOPIC, TextFault.INVALID_OUTPUT):
        # K-49: eksik/bozuk öneri listesi ayıklanır; kalan geçerli öneriler döner
        assert resp.status_code == 200
        assert len(resp.json()["suggestions"]) < 5
    else:
        assert (resp.status_code, resp.json()["error"]["code"]) == EXPECTED[fault]
    assert "Traceback" not in resp.text
    assert client.get("/api/health").status_code == 200  # süreç ayakta
    _faults(client).set_text(kind, TextFault.NONE)
    assert call().status_code == 200  # sonraki istek normal yanıtlanır


@pytest.mark.parametrize(
    ("kind", "fault", "reason"),
    [
        (AdapterKind.SPEECH, TextFault.TIMEOUT, "TTS_FAILED"),
        (AdapterKind.SPEECH, TextFault.SERVER_ERROR, "TTS_FAILED"),
        (AdapterKind.SPEECH, TextFault.INVALID_OUTPUT, "TTS_FAILED"),
        (AdapterKind.VISUAL, TextFault.TIMEOUT, "VISUAL_FAILED"),
        (AdapterKind.VISUAL, TextFault.SERVER_ERROR, "VISUAL_FAILED"),
        (AdapterKind.VISUAL, TextFault.INVALID_OUTPUT, "VISUAL_FAILED"),
    ],
)
def test_media_adapter_faults(
    client: TestClient, kind: AdapterKind, fault: TextFault, reason: str
) -> None:
    """Ses/görsel adaptörü render işinde: proje RENDER_FAILED + tanımlı neden; kota düşmez;
    uygulama sonraki render'ı başarıyla yapar. (Birleştirici ve platform yükleyicisi için
    zaman aşımı/5xx/geçersiz çıktı: test_render_service.FAILURES, test_publishing.)"""
    h = _login(client, "elif@kahveci.test")
    project = client.post("/api/projects", json=BODY, headers=h).json()
    pid = project["id"]
    assert client.post(f"/api/projects/{pid}/script", headers=h).status_code == 200
    _faults(client).set_text(kind, fault)
    assert client.post(f"/api/projects/{pid}/render", headers=h).status_code == 202
    client.app.state.jobs.drain()  # type: ignore[attr-defined]
    body = client.get(f"/api/projects/{pid}", headers=h).json()
    assert (body["status"], body["render_error"]) == ("RENDER_FAILED", reason)
    assert client.get("/api/me/quota", headers=h).json()["used"] == 0
    _faults(client).set_text(kind, TextFault.NONE)
    assert client.post(f"/api/projects/{pid}/render", headers=h).status_code == 202
    client.app.state.jobs.drain()  # type: ignore[attr-defined]
    assert client.get(f"/api/projects/{pid}", headers=h).json()["status"] == "RENDERED"
