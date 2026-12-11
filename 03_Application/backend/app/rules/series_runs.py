"""Seri çalıştırması karar tablosu (SRS 5.5, FR-18b). Koşullar D1→D4 sırasıyla
değerlendirilir; ilk sağlanmayan koşul kuralı belirler (sonrakiler "–")."""

from dataclasses import dataclass

from app.enums import PauseReason


@dataclass(frozen=True)
class RunDecision:
    rule: str  # "S1"…"S5"
    produce: bool
    reason: str | None  # SKIPPED nedeni (hata kodu)
    pause_reason: PauseReason | None  # S1–S3: seri PAUSED


def decide_run(
    *, account_active: bool, has_topic: bool, quota_ok: bool, slot_error: str | None
) -> RunDecision:
    """`slot_error`: D4 için `SCHEDULE_CONFLICT` (BR-06) veya slot zamanı artık planlanamıyorsa
    `SCHEDULE_OUT_OF_WINDOW` (C5; ör. sunucu kapalı kaldı, K-52); uygun ise None."""
    if not account_active:
        return RunDecision("S1", False, "ACCOUNT_NOT_AVAILABLE", PauseReason.ACCOUNT_NOT_AVAILABLE)
    if not has_topic:
        return RunDecision("S2", False, "QUEUE_EMPTY", PauseReason.QUEUE_EMPTY)
    if not quota_ok:
        return RunDecision("S3", False, "QUOTA_EXCEEDED", PauseReason.QUOTA_EXCEEDED)
    if slot_error is not None:
        return RunDecision("S4", False, slot_error, None)
    return RunDecision("S5", True, None, None)
