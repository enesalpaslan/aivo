"""Hata kataloğu ve global hata işleyicileri (SRS 6.5, NFR-05).

Beklenen her hata `raise AppError("KOD", fields={...})` ile üretilir; HTTP kodu ve
Türkçe mesaj buradaki katalogdan gelir. Yanıt biçimi her zaman:
`{"error": {"code", "message", "fields"}}`. Beklenmeyen hatalar 500
`INTERNAL_ERROR` döner; yanıtta yığın izi, SQL veya dosya yolu bulunmaz.
"""

import logging
from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("aivo.errors")  # app/logging.py maskeler


@dataclass(frozen=True)
class ErrorSpec:
    http_status: int
    message: str


# SRS v1.1 Bölüm 6.5 — kod → HTTP → Türkçe mesaj. test_errors.py tabloyla birebir karşılaştırır.
ERROR_CATALOG: dict[str, ErrorSpec] = {
    # 400
    "VALIDATION_ERROR": ErrorSpec(
        400, "Gönderilen bilgilerde hata var; işaretli alanları düzeltin."
    ),
    "SCHEDULE_OUT_OF_WINDOW": ErrorSpec(400, "Yayın zamanı izin verilen aralığın dışında."),
    "CAPTION_INVALID": ErrorSpec(400, "Açıklama veya hashtag'ler platform kurallarına uymuyor."),
    "BRAND_WORD_VIOLATION": ErrorSpec(
        400, "Metin, marka profilinde yasaklanan bir kelime içeriyor."
    ),
    # 401
    "INVALID_CREDENTIALS": ErrorSpec(401, "E-posta veya parola hatalı."),
    "UNAUTHENTICATED": ErrorSpec(401, "Bu işlem için giriş yapmalısınız."),
    # 403
    "ACCOUNT_SUSPENDED": ErrorSpec(403, "Hesabınız askıya alındı."),
    "FORBIDDEN": ErrorSpec(403, "Bu işlem için yetkiniz yok."),
    # 404
    "NOT_FOUND": ErrorSpec(404, "Aradığınız kayıt bulunamadı."),
    # 409
    "EMAIL_ALREADY_EXISTS": ErrorSpec(409, "Bu e-posta adresiyle kayıtlı bir hesap zaten var."),
    "BRAND_PROFILE_REQUIRED": ErrorSpec(409, "Bu işlem için önce marka profilinizi oluşturun."),
    "ACCOUNT_ALREADY_CONNECTED": ErrorSpec(409, "Bu sosyal medya hesabı zaten bağlı."),
    "PROJECT_STATE_INVALID": ErrorSpec(409, "Proje şu anki durumunda bu işleme uygun değil."),
    "PROJECT_HAS_ACTIVE_POSTS": ErrorSpec(409, "Projenin planlı veya süren yayınları var."),
    "QUOTA_EXCEEDED": ErrorSpec(409, "Bu ayki video üretim kotanız doldu."),
    # v2.0 (SRS_v2.0 6.5)
    "COST_LIMIT_EXCEEDED": ErrorSpec(409, "Videonun tahmini maliyeti video başı sınırı aşıyor."),
    "TREND_LIMIT_EXCEEDED": ErrorSpec(409, "Bugünkü trend taraması hakkınız doldu."),
    "TREND_REPORT_RUNNING": ErrorSpec(409, "Devam eden bir trend taramanız var."),
    "VIDEO_NOT_RENDERED": ErrorSpec(409, "Projenin videosu henüz hazır değil."),
    "ACCOUNT_NOT_AVAILABLE": ErrorSpec(409, "Seçilen sosyal medya hesabı kullanılamıyor."),
    "PLATFORM_NOT_TARGETED": ErrorSpec(409, "Video bu platform için hazırlanmadı."),
    "DURATION_OUT_OF_RANGE": ErrorSpec(409, "Video süresi bu platformun sınırları dışında."),
    "SCHEDULE_CONFLICT": ErrorSpec(409, "Bu hesapta 60 dakika içinde başka bir yayın var."),
    "POST_STATE_INVALID": ErrorSpec(409, "Yayın şu anki durumunda bu işleme uygun değil."),
    "CANCEL_WINDOW_CLOSED": ErrorSpec(
        409, "Yayın zamanına çok az kaldığı için artık iptal edilemez."
    ),
    "APPROVAL_WINDOW_CLOSED": ErrorSpec(409, "Bu videonun onay süresi doldu."),
    "SERIES_STATE_INVALID": ErrorSpec(409, "Seri şu anki durumunda bu işleme uygun değil."),
    "SERIES_LIMIT_EXCEEDED": ErrorSpec(409, "Planınızın aynı anda aktif seri sınırına ulaştınız."),
    "QUEUE_EMPTY": ErrorSpec(409, "Serinin konu kuyruğu boş."),
    "QUEUE_FULL": ErrorSpec(409, "Serinin konu kuyruğu dolu."),
    "TOPIC_DUPLICATE": ErrorSpec(409, "Bu konu seride zaten var."),
    "TOPIC_STATE_INVALID": ErrorSpec(409, "Konu şu anki durumunda bu işleme uygun değil."),
    "CANNOT_SUSPEND_SELF": ErrorSpec(409, "Kendi hesabınızı askıya alamazsınız."),
    # 423
    "ACCOUNT_LOCKED": ErrorSpec(
        423, "Çok sayıda hatalı giriş nedeniyle hesap geçici olarak kilitlendi."
    ),
    # 5xx
    "AI_INVALID_OUTPUT": ErrorSpec(
        502, "Yapay zekâ servisi geçersiz bir yanıt verdi; tekrar deneyin."
    ),
    "AI_SERVICE_UNAVAILABLE": ErrorSpec(
        503, "Yapay zekâ servisine şu an ulaşılamıyor; tekrar deneyin."
    ),
    "INTERNAL_ERROR": ErrorSpec(
        500, "Beklenmeyen bir hata oluştu; lütfen daha sonra tekrar deneyin."
    ),
}


class AppError(Exception):
    """Beklenen, kullanıcıya gösterilecek hata."""

    def __init__(self, code: str, fields: dict[str, str] | None = None) -> None:
        if code not in ERROR_CATALOG:
            raise ValueError(f"Bilinmeyen hata kodu: {code}")
        super().__init__(code)
        self.code = code
        self.fields: dict[str, str] = dict(fields or {})

    @property
    def http_status(self) -> int:
        return ERROR_CATALOG[self.code].http_status

    @property
    def message(self) -> str:
        return ERROR_CATALOG[self.code].message

    def to_body(self) -> dict[str, Any]:
        return {"error": {"code": self.code, "message": self.message, "fields": self.fields}}


def _response(err: AppError) -> JSONResponse:
    return JSONResponse(status_code=err.http_status, content=err.to_body())


def _field_name(loc: tuple[Any, ...]) -> str:
    # ("body", "title") → "title"; ("path", "item_id") → "item_id"; iç içe → "a.b"
    parts = [str(p) for p in loc[1:]] if loc and loc[0] in ("body", "query", "path") else []
    return ".".join(parts) or "body"


# Katalogdaki karşılığı olan çerçeve hataları; 405 "böyle bir işlem yok" olarak 404 sayılır
# (VARSAYIM, DECISIONS K-13).
_HTTP_STATUS_TO_CODE = {
    401: "UNAUTHENTICATED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    405: "NOT_FOUND",
}


async def _app_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)  # noqa: S101 — FastAPI yalnızca AppError için çağırır
    return _response(exc)


async def _validation_handler(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)  # noqa: S101
    fields = {_field_name(tuple(e.get("loc", ()))): "VALIDATION_ERROR" for e in exc.errors()}
    return _response(AppError("VALIDATION_ERROR", fields=fields))


async def _http_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)  # noqa: S101
    return _response(AppError(_HTTP_STATUS_TO_CODE.get(exc.status_code, "VALIDATION_ERROR")))


async def _unexpected_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Beklenmeyen hata: %s %s", request.method, request.url.path, exc_info=exc)
    return _response(AppError("INTERNAL_ERROR"))


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error_handler)
    app.add_exception_handler(RequestValidationError, _validation_handler)
    app.add_exception_handler(StarletteHTTPException, _http_error_handler)
    app.add_exception_handler(Exception, _unexpected_handler)
