"""Instagram Reels yükleyicisi (FR-22c, BR-09, K-106, K-109).

Birleşik giriş (K-122): istekler graph.facebook.com'a, hesap kimliği yolda gider.
(0) belirtecin erişim verdiği Instagram hesabı okunur; (1) `media_type=REELS` konteyneri,
video herkese açık imzalı `video_url`'den çekilir; (2) konteyner `status_code` FINISHED
olana dek sorgulanır;
(3) `media_publish`; (4) gönderinin kalıcı bağlantısı (`permalink`) okunur.
İşleme ERROR/EXPIRED ile biterse kalıcı hata; süre içinde bitmezse geçici
(`PLATFORM_TIMEOUT`, BR-09 ile yeniden denenir).
"""

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from app.adapters.base import AdapterError, PublishError, UploadResult
from app.adapters.real.http import HttpClient
from app.adapters.real.oauth import FORM, META_GRAPH, assigned_instagram_account, json_body

GRAPH = META_GRAPH
TIMEOUT_S = 60.0  # BR-09
POLL_INTERVAL_S = 5.0
POLL_ATTEMPTS = 60  # ≈ 5 dk
FALLBACK_URL = "https://www.instagram.com/"


class InstagramUploader:
    def __init__(
        self,
        http: HttpClient,
        *,
        video_url: Callable[[Path], str],
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._http = http
        self._video_url = video_url
        self._sleep = sleep

    def _post(self, path: str, fields: dict[str, str]) -> dict[str, Any]:
        body = urlencode(fields).encode()
        resp = self._http.request(
            "POST", f"{GRAPH}{path}", headers=FORM, body=body, timeout_s=TIMEOUT_S
        )
        return json_body(resp)

    def _get(self, path: str, fields: str, token: str) -> dict[str, Any]:
        query = urlencode({"fields": fields, "access_token": token})
        resp = self._http.request("GET", f"{GRAPH}{path}?{query}", headers={}, timeout_s=TIMEOUT_S)
        return json_body(resp)

    def _wait_until_ready(self, container: str, token: str) -> None:
        for _ in range(POLL_ATTEMPTS):
            status = str(self._get(f"/{container}", "status_code", token).get("status_code"))
            if status in {"FINISHED", "PUBLISHED"}:
                return
            if status in {"ERROR", "EXPIRED"}:
                raise PublishError("PLATFORM_4XX", transient=False)  # video işlenemedi
            self._sleep(POLL_INTERVAL_S)
        raise PublishError("PLATFORM_TIMEOUT", transient=True)

    def upload(
        self, *, access_token: str, video_path: Path, caption: str, title: str | None
    ) -> UploadResult:
        account = str(assigned_instagram_account(self._http, access_token, "id").get("id") or "")
        if not account:
            raise PublishError("PLATFORM_4XX", transient=False)
        created = self._post(
            f"/{account}/media",
            {
                "media_type": "REELS",
                "video_url": self._video_url(video_path),
                "caption": caption,
                "share_to_feed": "true",
                "access_token": access_token,
            },
        )
        container = str(created.get("id") or "")
        if not container:
            raise PublishError("PLATFORM_4XX", transient=False)
        self._wait_until_ready(container, access_token)
        published = self._post(
            f"/{account}/media_publish", {"creation_id": container, "access_token": access_token}
        )
        media_id = str(published.get("id") or "")
        if not media_id:
            raise PublishError("PLATFORM_4XX", transient=False)
        return UploadResult(platform_post_id=media_id, url=self._permalink(media_id, access_token))

    def _permalink(self, media_id: str, token: str) -> str:
        # Gönderi yayımlandı: bağlantı okunamazsa hata verme (yeniden deneme çift paylaşım olur)
        try:
            link = self._get(f"/{media_id}", "permalink", token).get("permalink")
        except (PublishError, AdapterError):
            link = None
        return str(link or FALLBACK_URL)
