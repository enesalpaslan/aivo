"""SQLAlchemy modelleri.

Her model modülü burada içe aktarılır; böylece `Base.metadata` tüm tabloları
tanır (Alembic autogenerate ve testler bu modüle dayanır).
"""

from app.db import Base
from app.models.auth_session import AuthSession
from app.models.brand_profile import BrandProfile
from app.models.caption import Caption
from app.models.job import Job
from app.models.notification import Notification
from app.models.post import PublishAttempt, ScheduledPost
from app.models.project import Scene, VideoProject
from app.models.render_job import RenderJob
from app.models.series import Series, SeriesRun, SeriesTopic
from app.models.social_account import OAuthState, SocialAccount
from app.models.trend import TrendIdea, TrendReport, TrendVideo
from app.models.user import User

__all__ = [
    "AuthSession",
    "Base",
    "BrandProfile",
    "Caption",
    "Job",
    "Notification",
    "OAuthState",
    "PublishAttempt",
    "RenderJob",
    "Scene",
    "ScheduledPost",
    "Series",
    "SeriesRun",
    "SeriesTopic",
    "SocialAccount",
    "TrendIdea",
    "TrendReport",
    "TrendVideo",
    "User",
    "VideoProject",
]
