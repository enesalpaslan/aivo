import pytest
from fastapi.testclient import TestClient


@pytest.mark.req("NFR-05")
def test_health_returns_ok_without_authentication(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
