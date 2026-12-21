"""Render planı maliyet tahmini ve video başı sınır (FR-21, BR-19; T22.5, K-100).

Plan varsayılan olarak 6 sn açılış klibi içerir; tahmin sınırı aşarsa klip 4 sn'ye
indirilir, yine aşarsa çıkarılır (FR-21(b)). Küçültülmüş plan da aşıyorsa
`COST_LIMIT_EXCEEDED` (FR-21(c)); tahmin sınıra **eşit** olabilir (BR-19).
DENEME modunda tahmin 0'dır ve plan klipsizdir (FR-21(e); deneme klibi yok).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal

from app.config import AdapterMode, Settings
from app.enums import ProjectStatus
from app.errors import AppError
from app.pricing import RenderPlanUsage, UnitPrices, estimate_usd

CLIP_STEPS = (6, 4, 0)  # FR-21(b): varsayılan → kısaltılmış → klipsiz
TEXT_CALLS_PER_VIDEO = 1  # senaryo üretimi (K-96)
ZERO = Decimal("0.00")


@dataclass(frozen=True)
class CostPolicy:
    prices: UnitPrices
    limit_usd: Decimal
    trial: bool  # DENEME modu (SRS 1.3): maliyet 0

    @classmethod
    def from_settings(cls, settings: Settings) -> "CostPolicy":
        return cls(
            prices=UnitPrices.from_settings(settings),
            limit_usd=settings.video_cost_limit_usd,
            trial=settings.adapter_mode is not AdapterMode.REAL,
        )


@dataclass(frozen=True)
class CostPlan:
    clip_seconds: int
    usage: RenderPlanUsage
    estimate_usd: Decimal
    trial: bool


def plan_usage(narrations: Sequence[str], clip_seconds: int) -> RenderPlanUsage:
    """Klip ilk sahnenin görselinin yerine geçer: görsel sayısı bir azalır (FR-20(b))."""
    images = max(len(narrations) - (1 if clip_seconds else 0), 0)
    return RenderPlanUsage(
        images=images,
        clip_seconds=clip_seconds,
        speech_chars=sum(len(text) for text in narrations),
        text_calls=TEXT_CALLS_PER_VIDEO,
    )


def choose_plan(narrations: Sequence[str], policy: CostPolicy) -> CostPlan:
    """FR-21(b)(c): sınıra sığan ilk plan; hiçbiri sığmazsa `COST_LIMIT_EXCEEDED`."""
    if policy.trial:
        return CostPlan(0, plan_usage(narrations, 0), ZERO, trial=True)
    for clip_seconds in CLIP_STEPS:
        usage = plan_usage(narrations, clip_seconds)
        estimate = estimate_usd(usage, policy.prices)
        if estimate <= policy.limit_usd:
            return CostPlan(clip_seconds, usage, estimate, trial=False)
    raise AppError("COST_LIMIT_EXCEEDED")


# DENEME modu ve `cost` verilmeyen çağrılar (testler) için: maliyet 0, klipsiz plan.
TRIAL_POLICY = CostPolicy(
    prices=UnitPrices(image=ZERO, clip_second=ZERO, speech_per_1k_chars=ZERO, text_call=ZERO),
    limit_usd=Decimal("1.00"),
    trial=True,
)

ESTIMABLE = frozenset({ProjectStatus.SCRIPT_READY, ProjectStatus.RENDER_FAILED})  # FR-21(a)


@dataclass(frozen=True)
class CostPreview:
    plan: CostPlan
    limit_usd: Decimal
    within_limit: bool


def preview_plan(
    status: ProjectStatus, narrations: Sequence[str], policy: CostPolicy
) -> CostPreview:
    """FR-21(a): proje ayrıntısındaki tahmin. Sınırı aşan projede en küçük (klipsiz) plan
    `within_limit=False` ile gösterilir; render başlatılırsa `COST_LIMIT_EXCEEDED` döner."""
    if status not in ESTIMABLE:
        raise AppError("PROJECT_STATE_INVALID")
    try:
        return CostPreview(choose_plan(narrations, policy), policy.limit_usd, True)
    except AppError:
        usage = plan_usage(narrations, 0)
        plan = CostPlan(0, usage, estimate_usd(usage, policy.prices), trial=False)
        return CostPreview(plan, policy.limit_usd, False)
