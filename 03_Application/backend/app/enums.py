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
    ACCOUNT_RECONNECT_REQUIRED = "ACCOUNT_RECONNECT_REQUIRED"  # FR-22(b), related_id: hesap
    TREND_COMPLETED = "TREND_COMPLETED"  # FR-23(g), related_id: trend raporu
    TREND_FAILED = "TREND_FAILED"  # FR-23(g)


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


class Language(StrEnum):
    """Video dili (FR-05)."""

    TR = "TR"
    EN = "EN"


class Voice(StrEnum):
    """Seslendirme sesi (FR-05, BR-18)."""

    TR_FEMALE = "TR_FEMALE"
    TR_MALE = "TR_MALE"
    EN_FEMALE = "EN_FEMALE"
    EN_MALE = "EN_MALE"


class VisualStyle(StrEnum):
    """Görsel stil (FR-05)."""

    REALISTIC = "REALISTIC"
    ILLUSTRATION = "ILLUSTRATION"
    MINIMAL = "MINIMAL"


class ProjectStatus(StrEnum):
    """Video projesi durumu (SRS 5.4 Şekil 2)."""

    DRAFT = "DRAFT"
    SCRIPT_READY = "SCRIPT_READY"
    RENDERING = "RENDERING"
    RENDERED = "RENDERED"
    RENDER_FAILED = "RENDER_FAILED"


class RenderJobStatus(StrEnum):
    """Render işi durumu (SRS 6.4 RenderJob; BR-03'te FAILED dışındakiler kotaya sayılır)."""

    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    SUCCEEDED = "SUCCEEDED"
    FAILED = "FAILED"


class AccountStatus(StrEnum):
    """Sosyal hesap durumu (SRS 1.3); saklanmaz, son geçerlilikten türetilir (FR-04b)."""

    ACTIVE = "ACTIVE"
    EXPIRED = "EXPIRED"


class PostStatus(StrEnum):
    """Planlı yayın durumu (SRS 5.4 Şekil 3)."""

    PENDING_APPROVAL = "PENDING_APPROVAL"
    SCHEDULED = "SCHEDULED"
    RETRY_WAIT = "RETRY_WAIT"
    PUBLISHING = "PUBLISHING"
    PUBLISHED = "PUBLISHED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


class AttemptResult(StrEnum):
    """Yayın denemesinin sonucu (SRS 6.4 PublishAttempt.result; BR-09 sınıfları, K-37)."""

    SUCCEEDED = "SUCCEEDED"
    TRANSIENT_ERROR = "TRANSIENT_ERROR"
    PERMANENT_ERROR = "PERMANENT_ERROR"


class Weekday(StrEnum):
    """Seri paylaşım günü (BR-14); sıra haftanın sırasıdır (Pazartesi ilk)."""

    MON = "MON"
    TUE = "TUE"
    WED = "WED"
    THU = "THU"
    FRI = "FRI"
    SAT = "SAT"
    SUN = "SUN"


class ApprovalMode(StrEnum):
    """Seri videolarının yayından önce onay bekleyip beklemeyeceği (FR-16a, FR-19)."""

    MANUAL_APPROVAL = "MANUAL_APPROVAL"
    AUTO_PUBLISH = "AUTO_PUBLISH"


class SeriesStatus(StrEnum):
    """Şekil 4 — içerik serisi durumları."""

    ACTIVE = "ACTIVE"
    PAUSED = "PAUSED"
    STOPPED = "STOPPED"


class PauseReason(StrEnum):
    """Sistem duraklatma nedeni (FR-16b, Şekil 4); kullanıcı duraklatmasında boş."""

    QUEUE_EMPTY = "QUEUE_EMPTY"
    QUOTA_EXCEEDED = "QUOTA_EXCEEDED"
    ACCOUNT_NOT_AVAILABLE = "ACCOUNT_NOT_AVAILABLE"
    PLAN_DOWNGRADE = "PLAN_DOWNGRADE"
    ACCOUNT_SUSPENDED = "ACCOUNT_SUSPENDED"


class TopicStatus(StrEnum):
    """Seri konusu durumları (SRS 5.6)."""

    QUEUED = "QUEUED"
    IN_PROGRESS = "IN_PROGRESS"
    PUBLISHED = "PUBLISHED"
    REMOVED = "REMOVED"


class SeriesRunStatus(StrEnum):
    """Seri çalıştırması durumları (SRS 6.4 SeriesRun)."""

    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    SKIPPED = "SKIPPED"


class TrendStatus(StrEnum):
    """Trend raporu durumu (FR-23a)."""

    QUEUED = "QUEUED"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class TrendStep(StrEnum):
    """Çalışan raporun o anki adımı (FR-23b–e, f)."""

    RESEARCH = "RESEARCH"  # arama ifadeleri
    COLLECT = "COLLECT"  # video arama ve seçim
    ANALYZE = "ANALYZE"  # video analizi
    ADAPT = "ADAPT"  # fikir üretimi ve denetim


class TrendFailReason(StrEnum):
    """FAILED raporun nedeni (FR-23c, d, e, g)."""

    NO_SOURCES = "NO_SOURCES"
    ANALYSIS_FAILED = "ANALYSIS_FAILED"
    NO_VALID_IDEAS = "NO_VALID_IDEAS"
    SOURCE_UNAVAILABLE = "SOURCE_UNAVAILABLE"
    AI_UNAVAILABLE = "AI_UNAVAILABLE"
