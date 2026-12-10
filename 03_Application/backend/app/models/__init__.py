"""SQLAlchemy modelleri.

Her model modülü burada içe aktarılır; böylece `Base.metadata` tüm tabloları
tanır (Alembic autogenerate ve testler bu modüle dayanır).
"""

from app.db import Base

__all__ = ["Base"]
