"""T22.5 — Maliyet tahmini ve video başı sınır (FR-21, BR-19): karar tablosu ve sınır değerler."""

from decimal import Decimal
from pathlib import Path

import pytest

from app.config import AdapterMode
from app.errors import AppError
from app.pricing import UnitPrices, estimate_usd
from app.services.cost import CLIP_STEPS, CostPolicy, choose_plan, plan_usage
from tests.conftest import make_settings

# Hesabı kolay olsun diye yuvarlak fiyatlar: görsel 0,10 · klip sn 0,05 · 1.000 karakter 0 · metin 0
PRICES = UnitPrices(
    image=Decimal("0.10"),
    clip_second=Decimal("0.05"),
    speech_per_1k_chars=Decimal("0"),
    text_call=Decimal("0"),
)
SIX = ["Sahne metni."] * 6  # 6 sahne → klipli 5 görsel, klipsiz 6 görsel


def _policy(limit: str, *, trial: bool = False) -> CostPolicy:
    return CostPolicy(prices=PRICES, limit_usd=Decimal(limit), trial=trial)


# Plan tutarları: 6 sn klip = 0,50 + 0,30 = 0,80 · 4 sn klip = 0,50 + 0,20 = 0,70 · klipsiz = 0,60


@pytest.mark.req("FR-21", "BR-19")
@pytest.mark.parametrize(
    ("limit", "clip", "estimate"),
    [
        ("5.00", 6, "0.80"),  # sınırın çok altında: varsayılan 6 sn klip
        ("0.80", 6, "0.80"),  # tahmin sınıra eşit: izinli (BR-19)
        ("0.79", 4, "0.70"),  # 1 sent fazla → klip 4 sn
        ("0.70", 4, "0.70"),
        ("0.69", 0, "0.60"),  # yine aşıyor → klipsiz
        ("0.60", 0, "0.60"),
    ],
)
def test_plan_is_reduced_step_by_step(limit: str, clip: int, estimate: str) -> None:
    plan = choose_plan(SIX, _policy(limit))
    assert (plan.clip_seconds, plan.estimate_usd, plan.trial) == (clip, Decimal(estimate), False)


@pytest.mark.req("FR-21", "BR-19")
def test_even_smallest_plan_over_limit_is_refused() -> None:
    with pytest.raises(AppError) as exc:
        choose_plan(SIX, _policy("0.59"))
    assert exc.value.code == "COST_LIMIT_EXCEEDED"
    assert exc.value.http_status == 409


@pytest.mark.req("FR-21")
def test_trial_mode_costs_nothing_and_has_no_clip() -> None:
    plan = choose_plan(SIX, _policy("0.10", trial=True))
    assert (plan.clip_seconds, plan.estimate_usd, plan.trial) == (0, Decimal("0.00"), True)


@pytest.mark.req("FR-21")
def test_clip_steps_follow_srs_order() -> None:
    assert CLIP_STEPS == (6, 4, 0)


@pytest.mark.req("FR-21")
def test_usage_items() -> None:
    usage = plan_usage(["abc", "de"], 6)
    assert (usage.images, usage.clip_seconds, usage.speech_chars, usage.text_calls) == (1, 6, 5, 1)
    assert plan_usage(["abc", "de"], 0).images == 2
    assert plan_usage([], 6).images == 0


@pytest.mark.req("FR-21", "BR-19", "NFR-10")
def test_default_prices_keep_typical_30_second_video_with_full_clip(tmp_path: Path) -> None:
    """30 sn video: 6 sahne, sahne başına ≈ 70 karakter → 6 sn klip sınıra sığar (K-96)."""
    settings = make_settings(
        tmp_path, adapter_mode=AdapterMode.REAL, gemini_api_key="k", pixabay_api_key="k"
    )
    plan = choose_plan(["x" * 70] * 6, CostPolicy.from_settings(settings))
    assert plan.clip_seconds == 6
    assert plan.estimate_usd <= Decimal("1.00")
    assert plan.estimate_usd == estimate_usd(plan.usage, UnitPrices.from_settings(settings))


@pytest.mark.req("FR-21")
def test_policy_from_settings_is_trial_unless_real_mode(tmp_path: Path) -> None:
    assert CostPolicy.from_settings(make_settings(tmp_path)).trial is True
    real = make_settings(
        tmp_path, adapter_mode=AdapterMode.REAL, gemini_api_key="k", pixabay_api_key="k"
    )
    policy = CostPolicy.from_settings(real)
    assert policy.trial is False
    assert policy.limit_usd == Decimal("1.00")
