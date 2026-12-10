"""AIVO FastAPI uygulaması.

Uygulama fabrikayla oluşturulur (`uvicorn --factory app.main:create_app`):
içe aktarma anında ortam değişkeni okunmaz, testler kendi `Settings`'ini verir.
Router'lar `/api` önekiyle kaydedilir. Worker, zamanlayıcı ve NFR-06 kurtarması
ilgili fazlarda `lifespan`'e eklenecek.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import Settings, get_settings, load_platform_profiles
from app.db import create_db_engine, make_session_factory
from app.routers import health


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    yield
    app.state.engine.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title="AIVO API", version="0.1.0", lifespan=_lifespan)
    app.state.settings = settings
    app.state.platform_profiles = load_platform_profiles(settings.platform_profiles_path)
    app.state.engine = create_db_engine(settings.database_url)
    app.state.session_factory = make_session_factory(app.state.engine)
    app.include_router(health.router, prefix="/api")
    return app
