"""AIVO FastAPI uygulaması.

Router'lar burada `/api` önekiyle kaydedilir. Başlangıç/kapanış kancaları
(worker, zamanlayıcı, NFR-06 kurtarması) ilgili fazlarda eklenecek.
"""

from fastapi import FastAPI

from app.routers import health


def create_app() -> FastAPI:
    app = FastAPI(title="AIVO API", version="0.1.0")
    app.include_router(health.router, prefix="/api")
    return app


app = create_app()
