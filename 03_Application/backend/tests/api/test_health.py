from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import APP_VERSION
from app.main import create_app
from tests.conftest import make_settings


@pytest.mark.req("NFR-05")
def test_health_returns_ok_without_authentication(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.req("FR-25")
def test_system_info_reports_demo_mode_without_authentication(client: TestClient) -> None:
    response = client.get("/api/system/info")

    assert response.status_code == 200
    assert response.json() == {
        "mode": "DENEME",
        "version": APP_VERSION,
        "platforms": ["YOUTUBE_SHORTS", "TIKTOK", "INSTAGRAM_REELS"],  # sandbox: hepsi
        "trends": True,  # mock video arama (K-114)
    }


@pytest.mark.req("FR-25")
def test_system_info_reports_real_mode(tmp_path: Path) -> None:
    settings = make_settings(
        tmp_path, adapter_mode="real", gemini_api_key="sahte", pixabay_api_key="sahte"
    )
    with TestClient(create_app(settings)) as real_client:
        assert real_client.get("/api/system/info").json()["mode"] == "GERCEK"
        # FR-22a (K-107): uygulama kimliği girilmemiş platform bağlanamaz, listelenmez
        assert real_client.get("/api/system/info").json()["platforms"] == []
        assert real_client.get("/api/system/info").json()["trends"] is False  # YouTube anahtarı yok
    settings = make_settings(
        tmp_path,
        adapter_mode="real",
        gemini_api_key="sahte",
        youtube_client_id="yt",
        youtube_client_secret="yt-gizli",
    )
    with TestClient(create_app(settings)) as real_client:
        assert real_client.get("/api/system/info").json()["platforms"] == ["YOUTUBE_SHORTS"]
