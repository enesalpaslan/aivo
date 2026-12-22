"""YouTube Data API v3 ile kısa video arama (FR-23c, BR-22, K-114).

`search.list` (100 birim; `videoDuration=short` < 4 dk, TR bölge/dil, en çok izlenen) →
`videos.list` (1 birim; süre, izlenme, görünürlük, dil). Rapor başına en çok 5 arama ifadesi
→ ≤ 505 birim (≤ 600 sınırı). Anahtar `X-goog-api-key` başlığıyla gönderilir (adreste ve
loglarda görünmez). HTTP hatası (kota 403 dâhil) → `AdapterUnavailable` (rapor
SOURCE_UNAVAILABLE olur).
"""

import re
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

from app.adapters.base import AdapterInvalidOutput, FoundVideo
from app.adapters.real.http import HttpClient, raise_for_status

API = "https://www.googleapis.com/youtube/v3"
TIMEOUT_S = 20.0
MAX_RESULTS = 25
QUOTA_PER_SEARCH = 101  # search.list 100 + videos.list 1
_DURATION = re.compile(r"^P(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?)?$")


def parse_duration(text: str) -> int:
    """ISO 8601 süre (ör. PT1M5S) → saniye; tanınmazsa 0."""
    m = _DURATION.match(text or "")
    if not m:
        return 0
    days, hours, minutes, seconds = (int(g or 0) for g in m.groups())
    return ((days * 24 + hours) * 60 + minutes) * 60 + seconds


def _thumbnail(snippet: dict[str, Any]) -> str:
    thumbs = snippet.get("thumbnails") or {}
    for size in ("high", "medium", "default"):
        url = (thumbs.get(size) or {}).get("url")
        if url:
            return str(url)
    return ""


def _video(item: dict[str, Any]) -> FoundVideo:
    snippet = item.get("snippet") or {}
    stats = item.get("statistics") or {}
    vid = str(item["id"])
    language = snippet.get("defaultAudioLanguage") or snippet.get("defaultLanguage")
    published = str(snippet.get("publishedAt", "")).replace("Z", "+00:00")
    return FoundVideo(
        platform_video_id=vid,
        title=str(snippet.get("title", "")),
        channel=str(snippet.get("channelTitle", "")),
        duration_s=parse_duration(str((item.get("contentDetails") or {}).get("duration", ""))),
        views=int(stats.get("viewCount") or 0),
        published_at=datetime.fromisoformat(published).astimezone(UTC),
        thumbnail_url=_thumbnail(snippet),
        url=f"https://www.youtube.com/shorts/{vid}",
        is_public=(item.get("status") or {}).get("privacyStatus") == "public",
        language=str(language) if language else None,
    )


class YouTubeVideoSearch:
    def __init__(self, http: HttpClient, api_key: str) -> None:
        self._http = http
        self._key = api_key

    def _get(self, path: str, params: dict[str, str]) -> dict[str, Any]:
        resp = self._http.request(
            "GET",
            f"{API}/{path}?{urlencode(params)}",
            headers={"X-goog-api-key": self._key},
            timeout_s=TIMEOUT_S,
        )
        raise_for_status(resp, "YouTube")
        data = resp.json()
        if not isinstance(data, dict):
            raise AdapterInvalidOutput("YouTube yanıtı beklenen biçimde değil")
        return data

    def search_short_videos(
        self, *, query: str, region: str, language: str, published_after: datetime
    ) -> list[FoundVideo]:
        found = self._get(
            "search",
            {
                "part": "snippet",
                "type": "video",
                "q": query,
                "videoDuration": "short",
                "regionCode": region,
                "relevanceLanguage": language.lower(),
                "publishedAfter": published_after.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "order": "viewCount",
                "maxResults": str(MAX_RESULTS),
            },
        )
        ids = [
            str(i["id"]["videoId"])
            for i in found.get("items", [])
            if isinstance(i.get("id"), dict) and i["id"].get("videoId")
        ]
        if not ids:
            return []
        details = self._get(
            "videos", {"part": "snippet,contentDetails,statistics,status", "id": ",".join(ids)}
        )
        try:
            return [_video(item) for item in details.get("items", [])]
        except (KeyError, TypeError, ValueError):
            raise AdapterInvalidOutput("YouTube video ayrıntısı okunamadı") from None
