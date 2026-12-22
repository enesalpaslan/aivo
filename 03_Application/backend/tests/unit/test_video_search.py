"""Video arama adaptörü (FR-23c, BR-22, K-114): YouTube Data API ve mock karşılığı."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from app.adapters.base import AdapterKind, AdapterTimeout, AdapterUnavailable
from app.adapters.faults import FaultInjector
from app.adapters.mock.trends import MockVideoSearch
from app.adapters.real.http import HttpResponse
from app.adapters.real.youtube_search import (
    QUOTA_PER_SEARCH,
    YouTubeVideoSearch,
    parse_duration,
)
from app.config import TextFault
from tests.unit.test_real_adapters import FakeHttp

AFTER = datetime(2026, 11, 22, 9, 0, tzinfo=UTC)
pytestmark = pytest.mark.req("FR-23")


def ok(data: object) -> HttpResponse:
    return HttpResponse(200, json.dumps(data).encode())


def query(call: dict[str, object]) -> dict[str, str]:
    return {k: v[0] for k, v in parse_qs(urlsplit(str(call["url"])).query).items()}


SEARCH = ok({"items": [{"id": {"videoId": "a1"}}, {"id": {"videoId": "b2"}}]})
DETAILS = ok(
    {
        "items": [
            {
                "id": "a1",
                "snippet": {
                    "title": "Evde filtre kahve",
                    "channelTitle": "Barista Ali",
                    "publishedAt": "2026-12-20T08:00:00Z",
                    "defaultAudioLanguage": "tr",
                    "thumbnails": {
                        "default": {"url": "https://i.ytimg.com/vi/a1/default.jpg"},
                        "high": {"url": "https://i.ytimg.com/vi/a1/hqdefault.jpg"},
                    },
                },
                "contentDetails": {"duration": "PT45S"},
                "statistics": {"viewCount": "12345"},
                "status": {"privacyStatus": "public"},
            },
            {
                "id": "b2",
                "snippet": {
                    "title": "Latte art",
                    "channelTitle": "Kahve TV",
                    "publishedAt": "2026-12-01T08:00:00Z",
                    "thumbnails": {"medium": {"url": "https://i.ytimg.com/vi/b2/mq.jpg"}},
                },
                "contentDetails": {"duration": "PT1M5S"},
                "statistics": {},
                "status": {"privacyStatus": "unlisted"},
            },
        ]
    }
)


def test_search_then_details_with_one_key_and_tr_filters() -> None:
    http = FakeHttp(SEARCH, DETAILS)
    found = YouTubeVideoSearch(http, "anahtar").search_short_videos(
        query="filtre kahve", region="TR", language="TR", published_after=AFTER
    )
    search, details = http.calls
    q = query(search)
    assert urlsplit(str(search["url"])).path == "/youtube/v3/search"
    assert q["q"] == "filtre kahve" and q["type"] == "video"
    assert (q["videoDuration"], q["regionCode"], q["relevanceLanguage"]) == ("short", "TR", "tr")
    assert q["publishedAfter"] == "2026-11-22T09:00:00Z"
    assert q["order"] == "viewCount" and q["part"] == "snippet"
    assert search["headers"]["X-goog-api-key"] == "anahtar"  # anahtar adreste değil
    assert "key" not in q
    dq = query(details)
    assert dq["id"] == "a1,b2" and dq["part"] == "snippet,contentDetails,statistics,status"
    first, second = found
    assert (first.platform_video_id, first.title, first.channel) == (
        "a1",
        "Evde filtre kahve",
        "Barista Ali",
    )
    assert (first.duration_s, first.views, first.language, first.is_public) == (
        45,
        12345,
        "tr",
        True,
    )
    assert first.published_at == datetime(2026, 12, 20, 8, 0, tzinfo=UTC)
    assert first.thumbnail_url == "https://i.ytimg.com/vi/a1/hqdefault.jpg"
    assert first.url == "https://www.youtube.com/shorts/a1"
    assert (second.duration_s, second.views, second.is_public, second.language) == (
        65,
        0,
        False,
        None,
    )


def test_no_results_skips_details_call() -> None:
    http = FakeHttp(ok({"items": []}))
    assert (
        YouTubeVideoSearch(http, "k").search_short_videos(
            query="x", region="TR", language="TR", published_after=AFTER
        )
        == []
    )
    assert len(http.calls) == 1


def test_quota_budget_fits_report_limit() -> None:
    assert QUOTA_PER_SEARCH * 5 <= 600  # 5 arama ifadesi, rapor başına ≤ 600 birim


@pytest.mark.parametrize("status", [403, 429, 500])
def test_http_errors_become_unavailable(status: int) -> None:
    with pytest.raises(AdapterUnavailable):
        YouTubeVideoSearch(FakeHttp(HttpResponse(status, b"{}")), "k").search_short_videos(
            query="x", region="TR", language="TR", published_after=AFTER
        )


@pytest.mark.parametrize(
    ("text", "seconds"),
    [("PT45S", 45), ("PT1M", 60), ("PT1M5S", 65), ("PT1H2M3S", 3723), ("P1DT1S", 86401), ("x", 0)],
)
def test_parse_duration(text: str, seconds: int) -> None:
    assert parse_duration(text) == seconds


# --- mock ---------------------------------------------------------------------------


def test_mock_is_deterministic_and_overlaps_between_queries() -> None:
    search = MockVideoSearch(FaultInjector())
    a = search.search_short_videos(query="kahve", region="TR", language="TR", published_after=AFTER)
    again = search.search_short_videos(
        query="kahve", region="TR", language="TR", published_after=AFTER
    )
    b = search.search_short_videos(query="tatlı", region="TR", language="TR", published_after=AFTER)
    assert a == again and len(a) >= 5
    assert {v.platform_video_id for v in a} & {v.platform_video_id for v in b}  # tekrar ayıklama
    assert all(AFTER < v.published_at <= AFTER + timedelta(days=30) for v in a)
    assert any(v.duration_s > 60 for v in a + b)  # BR-22 filtresi denenebilsin
    assert all(v.url.startswith("https://www.youtube.com/results?") for v in a)  # çalışan bağlantı


@pytest.mark.parametrize(
    ("fault", "error"),
    [(TextFault.TIMEOUT, AdapterTimeout), (TextFault.SERVER_ERROR, AdapterUnavailable)],
)
def test_mock_faults(fault: TextFault, error: type[Exception]) -> None:
    faults = FaultInjector()
    faults.set_text(AdapterKind.VIDEO_SEARCH, fault)
    with pytest.raises(error):
        MockVideoSearch(faults).search_short_videos(
            query="x", region="TR", language="TR", published_after=AFTER
        )


def test_mock_empty_result_fault() -> None:
    faults = FaultInjector()
    faults.set_text(AdapterKind.VIDEO_SEARCH, TextFault.INVALID_OUTPUT)
    assert (
        MockVideoSearch(faults).search_short_videos(
            query="x", region="TR", language="TR", published_after=AFTER
        )
        == []
    )


def test_real_factory_needs_youtube_key(tmp_path: Path) -> None:
    from app.adapters.factory import AdapterFactory, AdapterNotAvailable
    from tests.unit.test_real_adapters import GEMINI_KEY, make_settings

    plain = make_settings(tmp_path, adapter_mode="real", gemini_api_key=GEMINI_KEY)
    with pytest.raises(AdapterNotAvailable):
        AdapterFactory(
            settings=plain, faults=FaultInjector(), http_client=FakeHttp()
        ).video_search()
    keyed = make_settings(
        tmp_path, adapter_mode="real", gemini_api_key=GEMINI_KEY, youtube_api_key="yt-anahtar"
    )
    factory = AdapterFactory(settings=keyed, faults=FaultInjector(), http_client=FakeHttp())
    assert isinstance(factory.video_search(), YouTubeVideoSearch)
