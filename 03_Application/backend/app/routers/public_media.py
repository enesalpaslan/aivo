"""Oturumsuz, imzalı video bağlantısı (FR-22c, K-109): Instagram videoyu buradan çeker."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse

from app.clock import Clock, get_clock
from app.errors import AppError
from app.media_links import MediaLinkSigner

router = APIRouter(prefix="/public", tags=["public"])


@router.get(
    "/media/{token}",
    response_class=FileResponse,
    responses={200: {"content": {"video/mp4": {}}}},
)
def signed_media(
    token: str, request: Request, clock: Annotated[Clock, Depends(get_clock)]
) -> FileResponse:
    settings = request.app.state.settings
    relative = MediaLinkSigner.from_settings(settings, clock).verify(token)
    root = settings.media_dir.resolve()
    path = (root / relative).resolve() if relative else None
    if path is None or not path.is_relative_to(root) or not path.is_file():
        raise AppError("NOT_FOUND")  # imza/süre geçersiz ya da dosya yok: ayrım verilmez
    return FileResponse(path, media_type="video/mp4", headers={"Cache-Control": "no-store"})
