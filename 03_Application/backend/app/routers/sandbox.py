"""Sandbox platformunun sahte OAuth onay sayfası (FR-04a, X4; T4.6).

Gerçek platformdaki "AIVO hesabınıza erişmek istiyor" ekranını taklit eder. AIVO
oturumu gerektirmez (platformun sayfasıdır). Geri dönüş yalnızca aynı kökendeki
bir yola yapılır (açık yönlendirme yok).
"""

import hashlib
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


def _suggested_handle(state: str) -> str:
    """Her bağlama isteğine farklı kısa örnek ad (D-008): aynı ad iki AIVO hesabına bağlanamaz."""
    return f"deneme_{hashlib.sha256(state.encode()).hexdigest()[:4]}"


@router.get("/authorize", response_class=HTMLResponse)
def consent_page(
    platform: Platform,
    state: Annotated[str, Query(max_length=200)],
    redirect_uri: Annotated[str, Query(max_length=500)],
) -> HTMLResponse:
    _safe_redirect(redirect_uri)
    name = escape(PLATFORM_NAMES[platform])
    suggested = _suggested_handle(state)
    hidden = "".join(
        f'<input type="hidden" name="{k}" value="{escape(v)}">'
        for k, v in (("platform", platform.value), ("state", state), ("redirect_uri", redirect_uri))
    )
    html = f"""<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{name} — Deneme izni</title>
<style>*{{box-sizing:border-box}}
body{{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;background:#f6f7fb;color:#1c1f2e;
margin:0;padding:48px 16px;line-height:1.5}}
.box{{max-width:420px;margin:0 auto;background:#fff;border:1px solid #e3e5ee;border-radius:16px;
padding:24px}}
.tag{{display:inline-block;background:#fff4e0;color:#8a5300;border-radius:999px;padding:2px 10px;
font-size:13px}}
h1{{font-size:22px;margin:12px 0 8px}}
p{{margin:0 0 12px;color:#4a4f63}}
label{{display:block;margin:16px 0 4px;font-weight:600}}
input{{width:100%;padding:10px 12px;border:1px solid #c9ccd8;border-radius:10px;font-size:16px}}
.hint{{font-size:13px;margin-top:4px}}
.actions{{display:flex;gap:8px;margin-top:20px}}
button{{flex:1;padding:12px;border-radius:10px;border:1px solid #c9ccd8;background:#fff;
font-size:15px;font-weight:600;cursor:pointer}}
button[value=allow]{{background:#4f46e5;border-color:#4f46e5;color:#fff}}</style></head>
<body><div class="box">
<span class="tag">Deneme — gerçek {name} değil</span>
<h1>AIVO, {name} hesabına video yüklemek istiyor</h1>
<p>Deneme modunda gerçek bir hesap bağlanmaz. İzin verirsen aşağıdaki adla örnek bir hesap
oluşturulur ve videolar yalnızca AIVO içinde "paylaşılmış" görünür.</p>
<form method="get" action="decision">{hidden}
<label for="handle">Örnek hesap adı</label>
<input id="handle" name="handle" value="{suggested}" pattern="[a-z0-9_.]{{1,30}}" required>
<p class="hint">Küçük harf, rakam, nokta ve alt çizgi; en fazla 30 karakter.</p>
<div class="actions"><button type="submit" name="decision" value="deny">Reddet</button>
<button type="submit" name="decision" value="allow">İzin ver</button></div>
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
