"""Sandbox platformunun sahte OAuth onay sayfası (FR-04a, X4; T4.6).

Gerçek platformdaki "AIVO hesabınıza erişmek istiyor" ekranını taklit eder. AIVO
oturumu gerektirmez (platformun sayfasıdır). Geri dönüş yalnızca aynı kökendeki
bir yola yapılır (açık yönlendirme yok).
"""

from html import escape
from typing import Annotated
from urllib.parse import urlencode

from fastapi import APIRouter, Query
from fastapi.responses import HTMLResponse, RedirectResponse

from app.adapters.sandbox.publisher import DEFAULT_HANDLE, HANDLE_RE, make_code
from app.enums import Platform
from app.errors import AppError

router = APIRouter(prefix="/sandbox/oauth", tags=["sandbox"])

PLATFORM_NAMES = {
    Platform.YOUTUBE_SHORTS: "YouTube Shorts",
    Platform.TIKTOK: "TikTok",
    Platform.INSTAGRAM_REELS: "Instagram Reels",
}


def _safe_redirect(uri: str) -> str:
    if not uri.startswith("/") or uri.startswith("//") or "\\" in uri:
        raise AppError("VALIDATION_ERROR", fields={"redirect_uri": "VALIDATION_ERROR"})
    return uri


@router.get("/authorize", response_class=HTMLResponse)
def consent_page(
    platform: Platform,
    state: Annotated[str, Query(max_length=200)],
    redirect_uri: Annotated[str, Query(max_length=500)],
) -> HTMLResponse:
    _safe_redirect(redirect_uri)
    name = escape(PLATFORM_NAMES[platform])
    hidden = "".join(
        f'<input type="hidden" name="{k}" value="{escape(v)}">'
        for k, v in (("platform", platform.value), ("state", state), ("redirect_uri", redirect_uri))
    )
    html = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><title>{name} — Sandbox izin</title>
<style>body{{font-family:system-ui,sans-serif;max-width:420px;margin:60px auto;padding:0 16px}}
.box{{border:1px solid #ccc;border-radius:12px;padding:24px}}
button{{padding:8px 16px;margin-right:8px}}
label{{display:block;margin:16px 0 4px}}</style></head>
<body><div class="box">
<p><strong>{name}</strong> (sandbox — gerçek platform değil)</p>
<h1>AIVO hesabınıza video yüklemek istiyor</h1>
<form method="get" action="decision">{hidden}
<label for="handle">Sahte hesap adı</label>
<input id="handle" name="handle" value="{DEFAULT_HANDLE}" pattern="[a-z0-9_.]{{1,30}}" required>
<p><button type="submit" name="decision" value="allow">İzin ver</button>
<button type="submit" name="decision" value="deny">Reddet</button></p>
</form></div></body></html>"""
    return HTMLResponse(html)


@router.get("/decision")
def decision(
    platform: Platform,
    state: Annotated[str, Query(max_length=200)],
    redirect_uri: Annotated[str, Query(max_length=500)],
    decision: Annotated[str, Query(pattern="^(allow|deny)$")],
    handle: Annotated[str, Query(max_length=30)] = DEFAULT_HANDLE,
) -> RedirectResponse:
    target = _safe_redirect(redirect_uri)
    if decision == "deny":
        params = {"error": "access_denied", "state": state}
    else:
        if not HANDLE_RE.match(handle):
            raise AppError("VALIDATION_ERROR", fields={"handle": "VALIDATION_ERROR"})
        params = {"code": make_code(platform, handle), "state": state}
    separator = "&" if "?" in target else "?"
    return RedirectResponse(f"{target}{separator}{urlencode(params)}", status_code=303)
