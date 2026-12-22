"""AIVO FastAPI uygulaması.

Uygulama fabrikayla oluşturulur (`uvicorn --factory app.main:create_app`):
içe aktarma anında ortam değişkeni okunmaz, testler kendi `Settings`'ini verir.
Router'lar `/api` önekiyle kaydedilir. Worker, zamanlayıcı ve NFR-06 kurtarması
ilgili fazlarda `lifespan`'e eklenecek.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import APP_VERSION
from app.adapters.factory import AdapterFactory
from app.clock import Clock, FakeClock, SystemClock
from app.config import Settings, get_settings, load_platform_profiles
from app.db import create_db_engine, make_session_factory
from app.errors import register_error_handlers
from app.jobs.worker import BackgroundLoop, JobSystem
from app.logging import configure_logging
from app.routers import (
    admin,
    auth,
    brand_profile,
    health,
    me,
    notifications,
    posts,
    projects,
    public_media,
    sandbox,
    series,
    social_accounts,
    testing,
    trends,
)
from app.security import TokenCipher
from app.services.approval_expiry import register_approval_expiry
from app.services.publishing import register_publishing
from app.services.render import register_render
from app.services.series_production import SeriesProduction
from app.services.series_runs import register_series_runs
from app.services.token_refresh import register_token_refresh
from app.services.trends import register_trends


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    jobs: JobSystem = app.state.jobs
    loop: BackgroundLoop | None = None
    if app.state.settings.background_worker:
        jobs.recover()  # NFR-06: worker başlamadan önce yarım kalanları düzelt
        loop = BackgroundLoop(jobs)
        loop.start()
    try:
        yield
    finally:
        if loop is not None:
            loop.stop()
        app.state.engine.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_dir)
    app = FastAPI(title="AIVO API", version=APP_VERSION, lifespan=_lifespan)
    app.state.settings = settings
    app.state.platform_profiles = load_platform_profiles(settings.platform_profiles_path)
    # Test modunda saat ileri alınabilir (C-07); aksi hâlde sistem saati.
    clock: Clock = FakeClock() if settings.test_mode else SystemClock()
    app.state.clock = clock
    app.state.engine = create_db_engine(settings.database_url)
    app.state.session_factory = make_session_factory(app.state.engine)
    app.state.jobs = JobSystem(app.state.session_factory, clock)
    app.state.adapters = AdapterFactory.from_settings(settings, clock)
    production = SeriesProduction(app.state.adapters, app.state.platform_profiles)
    register_render(
        app.state.jobs, app.state.adapters, settings.media_dir, hooks=[production.after_render]
    )
    production.register(app.state.jobs)
    register_publishing(
        app.state.jobs, app.state.adapters, TokenCipher.from_settings(settings), settings.media_dir
    )
    register_series_runs(app.state.jobs, clock)
    register_approval_expiry(app.state.jobs, clock)
    register_token_refresh(app.state.jobs, app.state.adapters, TokenCipher.from_settings(settings))
    register_trends(app.state.jobs, app.state.adapters)
    register_error_handlers(app)
    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(brand_profile.router, prefix="/api")
    app.include_router(projects.router, prefix="/api")
    app.include_router(me.router, prefix="/api")
    app.include_router(social_accounts.router, prefix="/api")
    app.include_router(social_accounts.callback_router, prefix="/api")
    app.include_router(public_media.router, prefix="/api")
    app.include_router(posts.router, prefix="/api")
    app.include_router(series.router, prefix="/api")
    app.include_router(notifications.router, prefix="/api")
    app.include_router(trends.router, prefix="/api")
    app.include_router(admin.router, prefix="/api")
    app.include_router(sandbox.router, prefix="/api")  # v1.0: platformlar yalnızca sandbox (X4)
    if settings.test_mode:  # C-07: kapalıyken /api/test/* hiç yok → 404
        app.include_router(testing.router, prefix="/api")
    return app
