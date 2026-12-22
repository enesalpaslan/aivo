"""YouTube Shorts yükleyicisi (FR-22c/d, BR-09, K-106).

Resumable `videos.insert`: (1) üst veri ile oturum açılır, yanıtın `Location` başlığı yükleme
adresidir; (2) video baytları o adrese tek parça gönderilir (Shorts dosyaları birkaç MB).
Başlık senaryo başlığından (≤100 karakter, `<` `>` YouTube'da yasak); açıklama yayın metni +
`#Shorts` (yoksa ve BR-07 sınırına sığarsa; metin kesilmez, D-014). Videolar herkese açık
istenir; platformun
uyguladığı görünürlük yanıttaki `status.privacyStatus`'tan okunur (denetlenmemiş projelerde
gizli kalabilir, SRS 2.5 v2.0 (a)). Yapay zekâyla üretildiği `containsSyntheticMedia` ile
beyan edilir.
"""

import json
import re
from pathlib import Path
from urllib.parse import urlencode

from app.adapters.base import PublishError, UploadResult
from app.adapters.real.http import HttpClient, ensure_https
from app.adapters.real.oauth import json_body, platform_error

INSERT_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
SHORTS_URL = "https://youtube.com/shorts/{id}"
TIMEOUT_S = 60.0  # BR-09: 60 sn içinde yanıt yoksa geçici hata
TITLE_MAX = 100
SHORTS_TAG = "#Shorts"
CATEGORY_PEOPLE_BLOGS = "22"
_HASHTAG = re.compile(r"#(\w+)")


def shorts_caption(caption: str, limit: int) -> str:
    """Yayın metnine `#Shorts` ekler (yoksa ve BR-07 sınırına sığıyorsa).

    Sığmazsa metin kesilmez (D-014: kullanıcının son etiketi düşüyordu); YouTube dikey ve kısa
    videoyu etiket olmadan da Shorts sayar, etiket yalnızca ipucudur."""
    text = caption.strip()
    if SHORTS_TAG.lower() in text.lower():
        return text
    if not text:
        return SHORTS_TAG
    with_tag = f"{text} {SHORTS_TAG}"
    return with_tag if len(with_tag) <= limit else text


def _title(title: str | None, caption: str) -> str:
    raw = (title or "").strip() or _HASHTAG.sub("", caption).strip() or "Kısa video"
    clean = " ".join(raw.replace("<", "").replace(">", "").split())
    return clean[:TITLE_MAX]


class YouTubeUploader:
    def __init__(self, http: HttpClient, *, caption_max_length: int) -> None:
        self._http = http
        self._limit = caption_max_length

    def upload(
        self, *, access_token: str, video_path: Path, caption: str, title: str | None
    ) -> UploadResult:
        description = shorts_caption(caption, self._limit)
        metadata = {
            "snippet": {
                "title": _title(title, caption),
                "description": description,
                "tags": _HASHTAG.findall(description),
                "categoryId": CATEGORY_PEOPLE_BLOGS,
            },
            "status": {
                "privacyStatus": "public",
                "selfDeclaredMadeForKids": False,
                "containsSyntheticMedia": True,
            },
        }
        data = video_path.read_bytes()
        auth = {"Authorization": f"Bearer {access_token}"}
        query = urlencode({"uploadType": "resumable", "part": "snippet,status"})
        init = self._http.request(
            "POST",
            f"{INSERT_URL}?{query}",
            headers={
                **auth,
                "Content-Type": "application/json; charset=UTF-8",
                "X-Upload-Content-Type": "video/mp4",
                "X-Upload-Content-Length": str(len(data)),
            },
            body=json.dumps(metadata).encode(),
            timeout_s=TIMEOUT_S,
        )
        if not init.ok:
            raise platform_error(init)
        session_url = init.headers.get("location", "")
        try:
            ensure_https(session_url)
        except ValueError:
            raise PublishError("PLATFORM_4XX", transient=False) from None
        video = json_body(
            self._http.request(
                "PUT",
                session_url,
                headers={**auth, "Content-Type": "video/mp4"},
                body=data,
                timeout_s=TIMEOUT_S,
            )
        )
        video_id = str(video.get("id") or "")
        if not video_id:
            raise PublishError("PLATFORM_4XX", transient=False)
        status = video.get("status")
        visibility = status.get("privacyStatus") if isinstance(status, dict) else None
        return UploadResult(
            platform_post_id=video_id,
            url=SHORTS_URL.format(id=video_id),
            visibility=str(visibility) if visibility else None,
        )
