"""Birden fazla katmanın paylaştığı sabit değer kümeleri (SRS 6.4'teki adlarla birebir)."""

from enum import StrEnum


class Platform(StrEnum):
    YOUTUBE_SHORTS = "YOUTUBE_SHORTS"
    TIKTOK = "TIKTOK"
    INSTAGRAM_REELS = "INSTAGRAM_REELS"


class JobStatus(StrEnum):
    """Arka plan işi durumu (altyapı; SRS'teki iş durumlarından bağımsız)."""

    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    DONE = "DONE"
    FAILED = "FAILED"
