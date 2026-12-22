"""TikTok yükleyicisi (FR-22c/e, BR-09, K-106, K-110).

Content Posting API, doğrudan paylaşım: creator info (görünürlük seçenekleri, kullanıcı adı)
→ `video/init` (`FILE_UPLOAD`, tek parça; Shorts dosyaları 64 MB sınırının çok altında)
→ baytlar `upload_url`'ye PUT → `status/fetch` sorgusu. Denetlenmemiş uygulama yalnızca
`SELF_ONLY` paylaşabilir; `TIKTOK_AUDITED=true` ise herkese açık seçilir. Video gönderildikten
sonra işleme sürerse hata verilmez (TikTok kendisi yayımlar; yeniden deneme çift paylaşım olur):
yayın kimliği ve profil adresi kaydedilir. Yapay zekâ içeriği `is_aigc` ile beyan edilir.
"""

import json
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from app.adapters.base import PublishError, UploadResult
from app.adapters.real.http import HttpClient, ensure_https
from app.adapters.real.oauth import json_body, platform_error

API = "https://open.tiktokapis.com/v2/post/publish"
TIMEOUT_S = 60.0  # BR-09
POLL_INTERVAL_S = 5.0
POLL_ATTEMPTS = 60  # ≈ 5 dk
PRIVATE = "SELF_ONLY"
PUBLIC = "PUBLIC_TO_EVERYONE"
JSON = "application/json; charset=UTF-8"


class TikTokUploader:
    def __init__(
        self,
        http: HttpClient,
        *,
        audited: bool = False,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._http = http
        self._audited = audited
        self._sleep = sleep

    def _call(self, path: str, token: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        resp = self._http.request(
            "POST",
            f"{API}{path}",
            headers={"Authorization": f"Bearer {token}", "Content-Type": JSON},
            body=json.dumps(payload or {}).encode(),
            timeout_s=TIMEOUT_S,
        )
        body = json_body(resp)
        error = body.get("error")
        if isinstance(error, dict) and error.get("code") not in (None, "ok"):
            raise PublishError("PLATFORM_4XX", transient=False)  # ör. spam/kota: kalıcı
        data = body.get("data")
        return data if isinstance(data, dict) else {}

    def _privacy(self, options: object) -> str:
        allowed = options if isinstance(options, list) else []
        if self._audited and PUBLIC in allowed:
            return PUBLIC
        return PRIVATE

    def _send(self, url: str, data: bytes) -> None:
        try:
            ensure_https(url)
        except ValueError:
            raise PublishError("PLATFORM_4XX", transient=False) from None
        size = len(data)
        resp = self._http.request(
            "PUT",
            url,
            headers={
                "Content-Type": "video/mp4",
                "Content-Length": str(size),
                "Content-Range": f"bytes 0-{size - 1}/{size}",
            },
            body=data,
            timeout_s=TIMEOUT_S,
        )
        if not resp.ok:
            raise platform_error(resp)

    def _wait(self, publish_id: str, token: str) -> str | None:
        """Yayımlandıysa herkese açık gönderi kimliği (varsa); hâlâ işleniyorsa None."""
        for _ in range(POLL_ATTEMPTS):
            status = self._call("/status/fetch/", token, {"publish_id": publish_id})
            state = status.get("status")
            if state == "FAILED":
                raise PublishError("PLATFORM_4XX", transient=False)
            if state == "PUBLISH_COMPLETE":
                ids = status.get("publicaly_available_post_id")  # TikTok API'deki yazımıyla
                return str(ids[0]) if isinstance(ids, list) and ids else None
            self._sleep(POLL_INTERVAL_S)
        return None

    def upload(
        self, *, access_token: str, video_path: Path, caption: str, title: str | None
    ) -> UploadResult:
        creator = self._call("/creator_info/query/", access_token)
        privacy = self._privacy(creator.get("privacy_level_options"))
        data = video_path.read_bytes()
        init = self._call(
            "/video/init/",
            access_token,
            {
                "post_info": {"title": caption, "privacy_level": privacy, "is_aigc": True},
                "source_info": {
                    "source": "FILE_UPLOAD",
                    "video_size": len(data),
                    "chunk_size": len(data),
                    "total_chunk_count": 1,
                },
            },
        )
        publish_id = str(init.get("publish_id") or "")
        if not publish_id:
            raise PublishError("PLATFORM_4XX", transient=False)
        self._send(str(init.get("upload_url") or ""), data)
        post_id = self._wait(publish_id, access_token)
        username = str(creator.get("creator_username") or "").strip()
        profile = f"https://www.tiktok.com/@{username}" if username else "https://www.tiktok.com/"
        return UploadResult(
            platform_post_id=post_id or publish_id,
            url=f"{profile}/video/{post_id}" if post_id and username else profile,
            visibility=privacy,
        )
