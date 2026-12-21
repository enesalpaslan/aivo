"""Gerçek mod birim fiyatları ve render planı maliyet hesabı (BR-19, FR-21; K-96).

Fiyatlar yapılandırmadır (`PRICE_*_USD`, SRS 2.x varsayım (c)): Google fiyatı değişince
`.env`'den güncellenir, kod değişmez. Varsayılanlar 21.12.2026'da Google'ın resmi fiyat
sayfasından okunmuştur (K-96). Plan küçültme ve sınır kontrolü `services/cost.py`'dedir (T22.5).
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.config import Settings

CENT = Decimal("0.01")
_THOUSAND = Decimal(1000)


@dataclass(frozen=True)
class UnitPrices:
    """ABD doları: görsel, klip saniyesi, 1.000 ses karakteri ve metin çağrısı başına."""

    image: Decimal
    clip_second: Decimal
    speech_per_1k_chars: Decimal
    text_call: Decimal

    @classmethod
    def from_settings(cls, settings: Settings) -> "UnitPrices":
        return cls(
            image=settings.price_image_usd,
            clip_second=settings.price_clip_second_usd,
            speech_per_1k_chars=settings.price_speech_1k_chars_usd,
            text_call=settings.price_text_call_usd,
        )


@dataclass(frozen=True)
class RenderPlanUsage:
    """Render planının kalemleri (FR-21(a)): görsel sayısı, klip saniyesi, ses karakteri."""

    images: int
    clip_seconds: int
    speech_chars: int
    text_calls: int

    def __post_init__(self) -> None:
        if min(self.images, self.clip_seconds, self.speech_chars, self.text_calls) < 0:
            raise ValueError("plan kalemleri negatif olamaz")


def estimate_usd(usage: RenderPlanUsage, prices: UnitPrices) -> Decimal:
    """Planın tahmini maliyeti, 2 ondalık (yarım yukarı yuvarlanır; FR-21(a))."""
    total = (
        usage.images * prices.image
        + usage.clip_seconds * prices.clip_second
        + Decimal(usage.speech_chars) / _THOUSAND * prices.speech_per_1k_chars
        + usage.text_calls * prices.text_call
    )
    return total.quantize(CENT, rounding=ROUND_HALF_UP)
