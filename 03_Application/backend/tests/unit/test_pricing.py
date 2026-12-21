"""T22.1 — Birim fiyat tablosu ve video başı maliyet sınırı yapılandırması (BR-19, K-96)."""

from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.pricing import RenderPlanUsage, UnitPrices, estimate_usd
from tests.conftest import make_settings


@pytest.mark.req("BR-19")
def test_default_unit_prices_come_from_settings(tmp_path: Path) -> None:
    prices = UnitPrices.from_settings(make_settings(tmp_path))
    assert prices == UnitPrices(
        image=Decimal("0.067"),
        clip_second=Decimal("0.07"),
        speech_per_1k_chars=Decimal("0.035"),
        text_call=Decimal("0.005"),
    )


@pytest.mark.req("BR-19")
def test_unit_prices_are_configurable(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, price_image_usd="0.05", price_clip_second_usd="0.1")
    prices = UnitPrices.from_settings(settings)
    assert (prices.image, prices.clip_second) == (Decimal("0.05"), Decimal("0.1"))


@pytest.mark.req("BR-19")
@pytest.mark.parametrize("value", ["0.10", "1.00", "5.00"])
def test_cost_limit_accepts_range_bounds(tmp_path: Path, value: str) -> None:
    assert make_settings(tmp_path, video_cost_limit_usd=value).video_cost_limit_usd == Decimal(
        value
    )


@pytest.mark.req("BR-19")
@pytest.mark.parametrize("value", ["0.09", "5.01", "0", "-1"])
def test_cost_limit_outside_range_refuses_to_start(tmp_path: Path, value: str) -> None:
    with pytest.raises(ValidationError, match="video_cost_limit_usd"):
        make_settings(tmp_path, video_cost_limit_usd=value)


@pytest.mark.req("BR-19")
def test_cost_limit_default_is_one_dollar(tmp_path: Path) -> None:
    assert make_settings(tmp_path).video_cost_limit_usd == Decimal("1.00")


@pytest.mark.req("BR-19")
@pytest.mark.parametrize("field", ["price_image_usd", "price_clip_second_usd"])
def test_negative_unit_price_rejected(tmp_path: Path, field: str) -> None:
    with pytest.raises(ValidationError):
        make_settings(tmp_path, **{field: "-0.01"})


PRICES = UnitPrices(
    image=Decimal("0.067"),
    clip_second=Decimal("0.07"),
    speech_per_1k_chars=Decimal("0.035"),
    text_call=Decimal("0.005"),
)


@pytest.mark.req("BR-19", "NFR-10")
def test_sample_30_second_video_stays_under_one_dollar() -> None:
    """K-96 örneği: 6 sahne (ilki klip), 6 sn klip, ≈ 420 ses karakteri, 3 metin çağrısı."""
    usage = RenderPlanUsage(images=5, clip_seconds=6, speech_chars=420, text_calls=3)
    assert estimate_usd(usage, PRICES) == Decimal("0.78")


@pytest.mark.req("BR-19")
def test_estimate_rounds_half_up_to_cents() -> None:
    usage = RenderPlanUsage(images=0, clip_seconds=0, speech_chars=0, text_calls=1)
    assert estimate_usd(usage, PRICES) == Decimal("0.01")  # 0,005 → 0,01
    assert estimate_usd(RenderPlanUsage(0, 0, 0, 0), PRICES) == Decimal("0.00")


@pytest.mark.req("BR-19")
def test_speech_priced_per_started_character_not_per_block() -> None:
    usage = RenderPlanUsage(images=0, clip_seconds=0, speech_chars=1000, text_calls=0)
    assert estimate_usd(usage, PRICES) == Decimal("0.04")  # 0,035
    usage = RenderPlanUsage(images=0, clip_seconds=0, speech_chars=500, text_calls=0)
    assert estimate_usd(usage, PRICES) == Decimal("0.02")  # 0,0175


@pytest.mark.req("BR-19")
def test_usage_rejects_negative_counts() -> None:
    with pytest.raises(ValueError):
        RenderPlanUsage(images=-1, clip_seconds=0, speech_chars=0, text_calls=0)
