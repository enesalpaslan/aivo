"""SQLAlchemy modelleri.

Her model modülü burada içe aktarılır; böylece `Base.metadata` tüm tabloları
tanır (Alembic autogenerate ve testler bu modüle dayanır).
"""

from app.db import Base
from app.models.job import Job
from app.models.notification import Notification
from app.models.user import User

__all__ = ["Base", "Job", "Notification", "User"]
