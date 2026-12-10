"""Mock metin adaptörleri (SRS 6.3, T4.2): senaryo, açıklama, konu önerisi.

Hepsi deterministiktir: aynı girdi → aynı çıktı (tohum girdinin SHA-256 özetinden).
Normal çıktı her zaman SRS kurallarına uyar:
- Senaryo FR-06b: başlık 1–100, 3–8 sahne, anlatım 1–300, görsel tanımı 1–200 karakter;
  marka profilindeki yasaklı kelimeler kullanılmaz (BR-13).
- Senaryo süresi: mock TTS kelime başına 0,4 sn (SRS 2.7); toplam kelime
  ⌈hedef/0,4⌉ → sahneler toplamı hedef süreye eşit veya en fazla 0,2 sn uzun (K-21).
- Açıklama BR-07 ve platformun yayın metni sınırı.
- Konular BR-01 (10–500 karakter), hariç tutulanlar atlanır (BR-15 eşitliği).
Hata enjeksiyonu: `faults.text_fault(kind)`; INVALID_OUTPUT kurala uymayan çıktı,
BANNED_WORD profildeki ilk yasaklı kelimeyi içeren çıktı döndürür.
"""

import hashlib
import math
import random
import re

from app.adapters.base import (
    AdapterInvalidOutput,
    AdapterKind,
    BrandContext,
    Caption,
    Script,
    ScriptScene,
)
from app.adapters.faults import FaultInjector
from app.config import PlatformProfile, TextFault
from app.enums import Language, Platform, Sector
from app.rules.banned_words import find_violations
from app.rules.text import tr_casefold

SECONDS_PER_WORD = 0.4  # SRS 2.7 — mock TTS ile aynı
MIN_SCENES, MAX_SCENES = 3, 8
SECONDS_PER_SCENE = 10  # 60 sn → 6 sahne (NFR-01 ölçüm senaryosu)
TITLE_MAX = 100
VISUAL_MAX = 200
# 300 karakterlik anlatım sınırı: en fazla 4 harfli kelimelerle 60 kelime + nokta = 300.
MAX_WORDS_PER_SCENE = 60
TOPIC_COUNT = 5
PILLAR_MAX = 200

_WORDS = {  # en fazla 4 harfli kelimeler (300 karakter sınırı)
    Language.TR: [
        "bu",
        "bir",
        "çok",
        "en",
        "her",
        "gün",
        "yeni",
        "tat",
        "koku",
        "renk",
        "ev",
        "iş",
        "yol",
        "an",
        "bol",
        "az",
        "iyi",
        "hoş",
        "sade",
        "ince",
        "kalp",
        "dost",
        "sen",
        "biz",
        "gel",
        "gör",
        "dene",
        "al",
        "ver",
        "sev",
        "süt",
        "çay",
        "kek",
        "ilk",
        "son",
        "hep",
        "daha",
        "ılık",
        "özel",
        "mis",
        "şu",
        "tam",
        "hız",
        "sıra",
    ],
    Language.EN: [
        "the",
        "new",
        "day",
        "cup",
        "hot",
        "sip",
        "joy",
        "best",
        "good",
        "try",
        "love",
        "home",
        "warm",
        "made",
        "with",
        "you",
        "we",
        "our",
        "for",
        "now",
        "come",
        "see",
        "fine",
        "real",
        "rich",
        "soft",
        "milk",
        "tea",
        "cake",
        "one",
        "all",
        "just",
        "more",
        "here",
        "bold",
        "pure",
        "kind",
        "easy",
    ],
}
_SCENE_LABEL = {Language.TR: "sahne", Language.EN: "scene"}

_PLATFORM_TAG = {
    Platform.YOUTUBE_SHORTS: "#shorts",
    Platform.TIKTOK: "#tiktok",
    Platform.INSTAGRAM_REELS: "#reels",
}

_SECTOR_TAG = {
    Sector.FOOD_BEVERAGE: "yiyecekicecek",
    Sector.RETAIL: "alisveris",
    Sector.BEAUTY_CARE: "guzellik",
    Sector.HEALTH_SPORT: "spor",
    Sector.REAL_ESTATE: "emlak",
    Sector.EDUCATION: "egitim",
    Sector.SERVICE: "hizmet",
    Sector.OTHER: "kobi",
}

_TOPIC_TEMPLATES = (
    "{pillar} hakkında 3 pratik ipucu",
    "{pillar} konusunda en sık yapılan hatalar",
    "{business} ile {pillar}: perde arkası",
    "{pillar} için müşterilerimizin en çok sorduğu soru",
    "Yeni başlayanlar için {pillar} rehberi",
    "{pillar} hakkında az bilinen bir gerçek",
    "{business} ekibinden {pillar} önerisi",
)


def _seed(*parts: object) -> int:
    digest = hashlib.sha256("\x1f".join(map(str, parts)).encode()).digest()
    return int.from_bytes(digest[:8], "big")


def _brand_key(brand: BrandContext) -> tuple[object, ...]:
    return (
        brand.business_name,
        brand.sector,
        brand.audience,
        brand.tone,
        brand.cta,
        brand.banned_words,
    )


def _first_banned(brand: BrandContext) -> str:
    """BANNED_WORD hatası için profildeki ilk yasaklı kelime; liste boşsa hata etkisizdir."""
    return brand.banned_words[0] if brand.banned_words else ""


def scene_plan(target_duration_s: int) -> list[int]:
    """Hedef süre → sahne başına kelime sayıları (toplam ⌈hedef / 0,4⌉, 3–8 sahne)."""
    scenes = min(MAX_SCENES, max(MIN_SCENES, round(target_duration_s / SECONDS_PER_SCENE)))
    total = min(math.ceil(target_duration_s / SECONDS_PER_WORD), scenes * MAX_WORDS_PER_SCENE)
    base, extra = divmod(total, scenes)
    return [base + (1 if i < extra else 0) for i in range(scenes)]


class MockScriptGenerator:
    def __init__(self, faults: FaultInjector) -> None:
        self._faults = faults

    def generate_script(
        self, *, topic: str, language: Language, target_duration_s: int, brand: BrandContext
    ) -> Script:
        fault = self._faults.text_fault(AdapterKind.SCRIPT)
        if fault is TextFault.INVALID_OUTPUT:
            # FR-06b'ye uymaz: boş başlık ve 2 sahne
            return Script(title="", scenes=(ScriptScene("a", "b"), ScriptScene("c", "d")))

        words = [w for w in _WORDS[language] if not find_violations(w, list(brand.banned_words))]
        if not words:
            raise AdapterInvalidOutput("yasaklı kelimeler dışında kelime kalmadı")
        rng = random.Random(_seed(topic, language, target_duration_s, *_brand_key(brand)))  # noqa: S311 — kriptografik değil
        label = _SCENE_LABEL[language]
        scenes = []
        for index, count in enumerate(scene_plan(target_duration_s), start=1):
            narration = " ".join(rng.choice(words) for _ in range(count)) + "."
            visual = f"{brand.business_name} — {label} {index}: {narration[:60]}"[:VISUAL_MAX]
            scenes.append(ScriptScene(narration, visual))

        title = topic.strip()[:TITLE_MAX].strip() or brand.business_name
        if fault is TextFault.BANNED_WORD and _first_banned(brand):
            first = scenes[0]
            scenes[0] = ScriptScene(
                f"{_first_banned(brand)} {first.narration}"[:300], first.visual_description
            )
        return Script(title=title, scenes=tuple(scenes))


def publish_text(caption: Caption) -> str:
    """Yayın metni: açıklama + (varsa) boşluk + boşlukla ayrılmış hashtag'ler (SRS 1.4)."""
    return " ".join((caption.text, *caption.hashtags))


def _hashtag(text: str) -> str:
    body = re.sub(r"[^\w]", "", text)[:49]
    return f"#{body}" if body else ""


class MockCaptionGenerator:
    def __init__(self, faults: FaultInjector, profiles: dict[Platform, PlatformProfile]) -> None:
        self._faults = faults
        self._profiles = profiles

    def generate_caption(
        self, *, script: Script, platform: Platform, brand: BrandContext
    ) -> Caption:
        fault = self._faults.text_fault(AdapterKind.CAPTION)
        if fault is TextFault.INVALID_OUTPUT:
            return Caption(text="", hashtags=("#", "#"))  # BR-07'ye uymaz

        profile = self._profiles[platform]
        tags = _hashtags(brand, platform)[: profile.max_hashtags]
        text = script.title.strip() or brand.business_name
        if fault is TextFault.BANNED_WORD and _first_banned(brand):
            text = f"{_first_banned(brand)} {text}"
        return _fit(text, tags, profile.caption_max_length)


def _hashtags(brand: BrandContext, platform: Platform) -> list[str]:
    """İşletme adı, sektör, platform etiketi; boş, tekrar ve yasaklı olanlar atlanır."""
    candidates = (
        _hashtag(brand.business_name),
        _hashtag(_SECTOR_TAG[brand.sector]),
        _PLATFORM_TAG[platform],
    )
    tags: list[str] = []
    for tag in candidates:
        duplicate = tag.casefold() in {t.casefold() for t in tags}
        if tag and not duplicate and not find_violations(tag, list(brand.banned_words)):
            tags.append(tag)
    return tags


def _fit(text: str, tags: list[str], max_length: int) -> Caption:
    """Yayın metni sınırına sığdırır: önce sondaki hashtag'ler, gerekirse açıklama kısaltılır."""
    while tags and len(publish_text(Caption(text, tuple(tags)))) > max_length:
        tags.pop()
    limit = max_length - len(publish_text(Caption("", tuple(tags))))
    return Caption(text=text[:limit].rstrip() or text[:1], hashtags=tuple(tags))


class MockTopicSuggester:
    def __init__(self, faults: FaultInjector) -> None:
        self._faults = faults

    def suggest_topics(
        self, *, brand: BrandContext, pillar: str, exclude: tuple[str, ...]
    ) -> list[str]:
        fault = self._faults.text_fault(AdapterKind.TOPIC)
        pillar = pillar.strip()[:PILLAR_MAX].strip()
        excluded = {tr_casefold(e.strip()) for e in exclude}
        start = _seed(pillar, *_brand_key(brand)) % len(_TOPIC_TEMPLATES)
        topics: list[str] = []
        n = 0
        while len(topics) < TOPIC_COUNT:
            template = _TOPIC_TEMPLATES[(start + n) % len(_TOPIC_TEMPLATES)]
            round_no = n // len(_TOPIC_TEMPLATES)
            topic = template.format(pillar=pillar, business=brand.business_name)
            if round_no:
                topic += f" ({round_no + 1}. bölüm)"
            if tr_casefold(topic) not in excluded and topic not in topics:
                topics.append(topic)
            n += 1
        if fault is TextFault.INVALID_OUTPUT:
            return topics[:3]  # 5 konu yerine 3
        if fault is TextFault.BANNED_WORD and _first_banned(brand):
            topics[0] = f"{_first_banned(brand)} {topics[0]}"
        return topics
