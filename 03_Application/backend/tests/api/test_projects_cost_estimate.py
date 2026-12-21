"""GET /api/projects/{id}/cost-estimate (FR-21(a)(e), BR-19)."""

from decimal import Decimal
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.config import AdapterMode
from app.enums import ProjectStatus
from app.errors import AppError
from app.pricing import UnitPrices
from app.services.cost import CostPolicy, preview_plan
from tests.api.test_projects_create import BODY
from tests.api.test_projects_script import _login


@pytest.fixture
def elif_(client: TestClient) -> dict[str, str]:
    return _login(client, "elif@kahveci.test")


def _ready(client: TestClient, headers: dict[str, str]) -> dict[str, Any]:
    project = client.post("/api/projects", json=BODY, headers=headers).json()
    resp = client.post(f"/api/projects/{project['id']}/script", headers=headers)
    assert resp.status_code == 200
    return dict(resp.json())


@pytest.mark.req("FR-21")
def test_trial_mode_estimate_is_zero(client: TestClient, elif_: dict[str, str]) -> None:
    pid = _ready(client, elif_)["id"]
    resp = client.get(f"/api/projects/{pid}/cost-estimate", headers=elif_)
    assert resp.status_code == 200
    body = resp.json()
    assert client.app.state.settings.adapter_mode is AdapterMode.MOCK  # type: ignore[attr-defined]
    assert Decimal(body["estimate_usd"]) == Decimal("0")
    assert body["trial"] is True and body["within_limit"] is True
    assert body["clip_seconds"] == 0
    assert body["images"] >= 3 and body["speech_chars"] > 0


@pytest.mark.req("FR-21")
def test_draft_project_has_no_estimate(client: TestClient, elif_: dict[str, str]) -> None:
    project = client.post("/api/projects", json=BODY, headers=elif_).json()
    resp = client.get(f"/api/projects/{project['id']}/cost-estimate", headers=elif_)
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "PROJECT_STATE_INVALID"


@pytest.mark.req("FR-21", "NFR-04")
def test_unknown_project_is_not_found(client: TestClient, elif_: dict[str, str]) -> None:
    assert client.get("/api/projects/999999/cost-estimate", headers=elif_).status_code == 404


PRICES = UnitPrices(
    image=Decimal("0.10"),
    clip_second=Decimal("0.05"),
    speech_per_1k_chars=Decimal("0"),
    text_call=Decimal("0"),
)


@pytest.mark.req("FR-21", "BR-19")
def test_preview_over_limit_shows_smallest_plan() -> None:
    policy = CostPolicy(prices=PRICES, limit_usd=Decimal("0.10"), trial=False)
    preview = preview_plan(ProjectStatus.RENDER_FAILED, ["a", "b", "c"], policy)
    assert preview.within_limit is False
    assert (preview.plan.clip_seconds, preview.plan.estimate_usd) == (0, Decimal("0.30"))


@pytest.mark.req("FR-21")
def test_preview_within_limit_uses_full_clip() -> None:
    policy = CostPolicy(prices=PRICES, limit_usd=Decimal("1.00"), trial=False)
    preview = preview_plan(ProjectStatus.SCRIPT_READY, ["a", "b", "c"], policy)
    assert preview.within_limit is True
    assert (preview.plan.clip_seconds, preview.plan.estimate_usd) == (6, Decimal("0.50"))


@pytest.mark.req("FR-21")
@pytest.mark.parametrize(
    "status", [ProjectStatus.DRAFT, ProjectStatus.RENDERING, ProjectStatus.RENDERED]
)
def test_preview_only_for_script_ready_or_failed(status: ProjectStatus) -> None:
    policy = CostPolicy(prices=PRICES, limit_usd=Decimal("1.00"), trial=False)
    with pytest.raises(AppError) as exc:
        preview_plan(status, ["a"], policy)
    assert exc.value.code == "PROJECT_STATE_INVALID"
