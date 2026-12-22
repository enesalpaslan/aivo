"""Trend adaptörlerinin mock karşılıkları (SRS 6.3; C-01, K-114). Ağa çıkmaz, deterministik.

Video arama: sabit 12 örnek videodan, arama ifadesine göre değişen 7'si döner (ifadeler arasında
ortak videolar olur; tekrar ayıklama denenir). Biri 60 sn'den uzun, biri 1.000 izlenmenin
altında (BR-22 filtresi). Küçük resim yoktur (arayüz "Deneme modu" yer tutucusu gösterir);
bağlantı, başlığın YouTube aramasıdır (çalışan, sahte olmayan adres).
"""

import hashlib
from datetime import datetime, timedelta
from urllib.parse import parse_qs, urlencode, urlsplit

from app.adapters.base import (
    AdapterKind,
    BrandContext,
    FoundVideo,
    IdeaProposal,
    SourceBrief,
    VideoAnalysis,
)
from app.adapters.faults import FaultInjector
from app.config import TextFault

# (kimlik, başlık, kanal, süre sn, izlenme, yayından gün sonra)
_SAMPLES = (
    ("mock-01", "Evde 3 adımda filtre kahve", "Kahve Atölyesi", 42, 184_000, 26),
    ("mock-02", "Sabah rutini: 30 saniyede kahvaltı", "Mutfak Notları", 30, 96_500, 24),
    ("mock-03", "Bu hatayı herkes yapıyor!", "Pratik Bilgiler", 38, 352_000, 20),
    ("mock-04", "Mahallenin en sevilen tatlısı", "Lezzet Durağı", 55, 61_200, 28),
    ("mock-05", "Önce / sonra: 1 dakikada dönüşüm", "Stil Rehberi", 48, 127_800, 15),
    ("mock-06", "Müşterilerimiz neden tekrar geliyor?", "Esnaf Hikâyeleri", 52, 23_400, 10),
    ("mock-07", "Kimsenin bilmediği püf noktası", "Usta İşi", 33, 410_000, 27),
    ("mock-08", "Sipariş hazırlanırken: kamera arkası", "Dükkân Günlüğü", 58, 8_900, 6),
    ("mock-09", "Yeni sezon: ilk bakış", "Trend Avcısı", 25, 74_000, 22),
    ("mock-10", "Uzun tarif videosu", "Tarif Defteri", 95, 990_000, 25),  # > 60 sn
    ("mock-11", "Deneme çekimi", "Yeni Kanal", 20, 640, 29),  # < 1.000 izlenme
    ("mock-12", "Soru-cevap: en çok sorulanlar", "Esnaf Hikâyeleri", 44, 41_000, 18),
)
_PER_QUERY = 7


class MockVideoSearch:
    def __init__(self, faults: FaultInjector) -> None:
        self._faults = faults

    def search_short_videos(
        self, *, query: str, region: str, language: str, published_after: datetime
    ) -> list[FoundVideo]:
        if self._faults.text_fault(AdapterKind.VIDEO_SEARCH) is TextFault.INVALID_OUTPUT:
            return []
        start = int(hashlib.sha256(query.encode()).hexdigest(), 16) % len(_SAMPLES)
        picked = [_SAMPLES[(start + i) % len(_SAMPLES)] for i in range(_PER_QUERY)]
        return [
            FoundVideo(
                platform_video_id=vid,
                title=title,
                channel=channel,
                duration_s=duration,
                views=views,
                published_at=published_after + timedelta(days=days),
                thumbnail_url="",
                url="https://www.youtube.com/results?" + urlencode({"search_query": title}),
                language=language.lower(),
            )
            for vid, title, channel, duration, views, days in picked
        ]


_STYLES = (
    "Tek kişinin kameraya konuştuğu, hızlı kesmeli anlatım",
    "Adım adım gösterim, her adımda ekranda kısa yazı",
    "Önce/sonra karşılaştırması, ritmik müzikle geçiş",
)
_VISUALS = (
    "Yakın çekimler, doğal gün ışığı, sıcak renkler",
    "Telefonla dikey çekim, sade arka plan, canlı renkler",
    "Ürün odaklı makro çekimler, yumuşak ışık",
)

_WHYS = (
    "Kısa, uygulanabilir bilgi veriyor ve izleyiciyi sonuna kadar tutuyor",
    "İlk saniyede bir soru soruyor; cevabı merak edip videoyu sonuna kadar izliyorlar",
    "Gerçek ve samimi görünüyor; izleyiciler kendilerini videoda buluyor",
    "Görsel olarak tatmin edici bir dönüşüm gösteriyor, tekrar izlemeye davet ediyor",
)


def _title_from(url: str) -> str:
    query = parse_qs(urlsplit(url).query).get("search_query")
    return query[0] if query else urlsplit(url).path.rsplit("/", 1)[-1] or "Kısa video"


class MockVideoAnalyzer:
    """Deterministik analiz (başlıktan); INVALID_OUTPUT kancayı boş bırakır (FR-23d denenir)."""

    def __init__(self, faults: FaultInjector) -> None:
        self._faults = faults

    def analyze_video(self, *, video_url: str, brand: BrandContext) -> VideoAnalysis:
        fault = self._faults.text_fault(AdapterKind.VIDEO_ANALYZER)
        title = _title_from(video_url)
        pick = int(hashlib.sha256(title.encode()).hexdigest(), 16)
        return VideoAnalysis(
            topic=f"“{title}” başlığıyla pratik bir ipucu paylaşılıyor",
            hook=""
            if fault is TextFault.INVALID_OUTPUT
            else "İlk saniyede merak uyandıran bir soru",
            style=_STYLES[pick % len(_STYLES)],
            visual=_VISUALS[pick % len(_VISUALS)],
            why=_WHYS[pick % len(_WHYS)],
        )


_QUERIES = ("kısa ipucu", "kamera arkası", "müşteri yorumu", "önce sonra", "günlük rutin")
# (başlık, kanca, sahne taslağı)
_IDEAS = (
    (
        "3 adımda en sevilen ürünümüz",
        "Bunu evde de deneyebilirsin, ama bir farkla",
        ("Ürünü yakın çekimde göster", "Üç adımı hızlıca anlat", "Sonucu ve davetini paylaş"),
    ),
    (
        "Müşterilerimizin en çok sorduğu soru",
        "Her gün bize soruluyor, cevabı burada",
        ("Soruyu ekrana yaz", "Kısa ve net cevabı ver", "Bir örnekle göster"),
    ),
    (
        "Kamera arkası: güne nasıl başlıyoruz",
        "Kapılar açılmadan önce neler oluyor?",
        ("Sabah hazırlığından kısa kesitler", "Ekibi tanıt", "İlk müşteriyi karşıla"),
    ),
    (
        "Önce ve sonra: farkı sen söyle",
        "İlk kareyle son kare arasındaki farka bak",
        ("Önceki hâli göster", "Hızlandırılmış dönüşüm", "Sonucu yan yana koy"),
    ),
    (
        "Bir uzmandan 30 saniyelik ipucu",
        "Çoğu kişi bunu yanlış yapıyor",
        ("Yaygın hatayı göster", "Doğrusunu uygula", "Kısa bir hatırlatmayla bitir"),
    ),
    (
        "Yeni sezonun ilk ürünü",
        "Bunu ilk sen gör",
        ("Ürünü merak uyandırarak aç", "Öne çıkan özelliğini göster", "Nerede bulunacağını söyle"),
    ),
    (
        "Bir günümüz 30 saniyede",
        "Bütün günü yarım dakikaya sığdırdık",
        ("Sabah, öğle, akşam kesitleri", "En yoğun anı göster", "Günü bir teşekkürle kapat"),
    ),
    (
        "Ekibimizin favorisi",
        "Ekibe sorduk: en çok hangisini seviyorsunuz?",
        ("Ekipten kısa cevaplar", "Favori ürünü göster", "İzleyiciye kendi favorisini sor"),
    ),
)


class MockTrendWriter:
    """Deterministik ifade ve fikirler. INVALID_OUTPUT: ifade yok ve boş başlıklı fikir;
    BANNED_WORD: kancaya markanın ilk yasaklı kelimesi eklenir (BR-20 denetimi denenir)."""

    def __init__(self, faults: FaultInjector) -> None:
        self._faults = faults

    def research_queries(self, *, brand: BrandContext) -> list[str]:
        if self._faults.text_fault(AdapterKind.TREND_WRITER) is TextFault.INVALID_OUTPUT:
            return []
        return list(_QUERIES)

    def adapt_ideas(
        self,
        *,
        brand: BrandContext,
        sources: list[SourceBrief],
        count: int,
        rejected: tuple[str, ...] = (),
    ) -> list[IdeaProposal]:
        fault = self._faults.text_fault(AdapterKind.TREND_WRITER)
        banned = brand.banned_words[0] if brand.banned_words else "yasaklı"
        ideas = []
        for i in range(count):
            title, hook, outline = _IDEAS[(i + len(rejected)) % len(_IDEAS)]
            if fault is TextFault.INVALID_OUTPUT:
                title = ""
            elif fault is TextFault.BANNED_WORD:
                hook = f"{hook} ({banned})"
            picked = (sources[i % len(sources)].video_id,) if sources else ()
            ideas.append(IdeaProposal(title, hook, outline, picked))
        return ideas
