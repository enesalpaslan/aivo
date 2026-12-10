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


class NotificationType(StrEnum):
    """Uygulama içi bildirim tipleri (SRS FR-13b, sırasıyla)."""

    RENDER_SUCCEEDED = "RENDER_SUCCEEDED"
    RENDER_FAILED = "RENDER_FAILED"
    POST_PUBLISHED = "POST_PUBLISHED"
    POST_FAILED = "POST_FAILED"
    POST_CANCELLED_BY_SYSTEM = "POST_CANCELLED_BY_SYSTEM"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    POST_EXPIRED = "POST_EXPIRED"
    SERIES_RUN_SKIPPED = "SERIES_RUN_SKIPPED"
    SERIES_PAUSED_BY_SYSTEM = "SERIES_PAUSED_BY_SYSTEM"


class Role(StrEnum):
    """SRS 2.3 kullanıcı sınıfları."""

    BUSINESS = "BUSINESS"
    ADMIN = "ADMIN"


class Plan(StrEnum):
    """SRS 2.3: Free (varsayılan) veya Pro; kotalar BR-03, BR-14."""

    FREE = "FREE"
    PRO = "PRO"


class UserStatus(StrEnum):
    """FR-14: hesap durumu."""

    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"


class Sector(StrEnum):
    """FR-15a sektör listesi (arayüz etiketleri Türkçe; K-18)."""

    FOOD_BEVERAGE = "FOOD_BEVERAGE"  # Yiyecek-İçecek
    RETAIL = "RETAIL"  # Perakende
    BEAUTY_CARE = "BEAUTY_CARE"  # Güzellik-Bakım
    HEALTH_SPORT = "HEALTH_SPORT"  # Sağlık-Spor
    REAL_ESTATE = "REAL_ESTATE"  # Emlak
    EDUCATION = "EDUCATION"  # Eğitim
    SERVICE = "SERVICE"  # Hizmet
    OTHER = "OTHER"  # Diğer


class Tone(StrEnum):
    """FR-15a ton listesi."""

    INFORMATIVE = "INFORMATIVE"
    ENTERTAINING = "ENTERTAINING"
    PERSUASIVE = "PERSUASIVE"
    FRIENDLY = "FRIENDLY"
