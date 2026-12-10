"""AIVO FastAPI uygulaması.

Uygulama fabrikayla oluşturulur (`uvicorn --factory app.main:create_app`):
içe aktarma anında ortam değişkeni okunmaz, testler kendi `Settings`'ini verir.
Router'lar `/api` önekiyle kaydedilir. Başlangıç/kapanış kancaları (worker,
zamanlayıcı, NFR-06 kurtarması) ilgili fazlarda eklenecek.
"""

from fastapi import FastAPI

from app.config import Settings, get_settings, load_platform_profiles
from app.routers import health


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    app = FastAPI(title="AIVO API", version="0.1.0")
    app.state.settings = settings
    app.state.platform_profiles = load_platform_profiles(settings.platform_profiles_path)
    app.include_router(health.router, prefix="/api")
    return app
