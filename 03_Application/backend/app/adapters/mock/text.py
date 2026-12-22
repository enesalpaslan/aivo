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

# Deneme modunda okunabilir anlatım (K-95): sektörden bağımsız, sıcak ve kısa cümleler.
# Uzun cümleler sahnenin kelime sayısını doldurur; 1–3 kelimelik kapanışlar artanı tamamlar.
_SENTENCES = {
    Language.TR: (
        "Bugün sana çok özel bir haberimiz var.",
        "Her detayı senin için özenle hazırladık.",
        "Gel, farkı kendin gör.",
        "Ekibimiz seni güler yüzle bekliyor.",
        "Sevdiklerinle paylaşmayı unutma.",
        "Kısa bir mola için en doğru yer burası.",
        "Müşterilerimiz bu deneyime bayılıyor.",
        "Hafta sonu planına bizi de ekle.",
        "Her gün yeni bir sürpriz seni bekliyor.",
        "Ne istediğini söyle, gerisini bize bırak.",
        "Kendine iyi bakmanın tam zamanı.",
        "Seni tekrar görmek için sabırsızlanıyoruz.",
        "Kaliteyi ilk anda hissedeceksin.",
        "Bu fırsatı sakın kaçırma.",
        "Yeni bir şey denemek için harika bir gün.",
        "Bizi takip et, hiçbir yeniliği kaçırma.",
    ),
    Language.EN: (
        "We have something special for you today.",
        "We made every detail just for you.",
        "Come and see the difference.",
        "Our team is waiting with a smile.",
        "Share it with the people you love.",
        "Treat yourself, you deserve it.",
        "Something new is waiting every day.",
        "Tell us what you need, we do the rest.",
        "We cannot wait to see you again.",
        "You will feel the quality right away.",
        "Do not miss this chance.",
        "Follow us so you never miss a thing.",
        "It is a great day to try something new.",
        "Add us to your weekend plans.",
    ),
}
_FILLERS = {
    Language.TR: {
        1: ("Kaçırma.", "Bekliyoruz."),
        2: ("Hemen gel.", "Seni bekliyoruz."),
        3: ("Seni çok bekliyoruz.", "Görüşmek üzere, sevgiyle."),
    },
    Language.EN: {
        1: ("Welcome.", "Enjoy."),
        2: ("See you.", "Come today."),
        3: ("See you soon.", "We miss you."),
    },
}
NARRATION_MAX = 300

_PLATFORM_TAG = {
    Platform.YOUTUBE_SHORTS: "#shorts",
    Platform.TIKTOK: "#tiktok",
    Platform.INSTAGRAM_REELS: "#reels",
}

_SECTOR_TAG = {
    Sector.FOOD_BEVERAGE: "lezzet",
    Sector.RETAIL: "alışveriş",
    Sector.BEAUTY_CARE: "güzellik",
    Sector.HEALTH_SPORT: "spor",
    Sector.REAL_ESTATE: "emlak",
    Sector.EDUCATION: "eğitim",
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


_TR_UPPER = {"i": "İ", "ı": "I"}


def _as_sentence(text: str) -> str:
    """Konu / kapanış çağrısını cümleye çevirir: baş harf büyük, sonda nokta."""
    text = " ".join(text.split())
    if not text:
        return ""
    first = _TR_UPPER.get(text[0], text[0].upper())
    text = first + text[1:]
    return text if text[-1] in ".!?" else text + "."


def _excerpt(text: str, limit: int = 60) -> str:
    """Görsel tanımı için kısa alıntı: kelimenin ortasından kesmez, kısaltınca "…" ekler."""
    if len(text) <= limit:
        return text
    cut = text[: limit + 1].rsplit(" ", 1)[0].rstrip(" ,.")
    return (cut or text[:limit]) + "…"


def _unused(options: list[str], taken: list[str] | set[str]) -> list[str]:
    return [s for s in options if s not in taken]


def _word_count(sentence: str) -> int:
    return len(sentence.split())


class _SentenceWriter:
    """Deneme modu anlatımı (K-95): sahnenin kelime sayısını (K-21) okunur cümlelerle tam doldurur.

    Cümle dizisi kurulamazsa veya 300 karakteri aşarsa `None` döner; çağıran kelime
    yöntemine düşer. Yasaklı kelime içeren cümleler hiç kullanılmaz (BR-13).
    """

    def __init__(self, language: Language, brand: BrandContext, rng: random.Random) -> None:
        self._banned = list(brand.banned_words)
        self._pool = [s for s in _SENTENCES[language] if self._allowed(s)]
        self._fillers = {
            n: [s for s in options if self._allowed(s)] for n, options in _FILLERS[language].items()
        }
        self._rng = rng
        self._used: set[str] = set()

    def _allowed(self, sentence: str) -> bool:
        return bool(sentence) and not find_violations(sentence, self._banned)

    def write(self, count: int, lead: str, tail: str) -> str | None:
        """Konu (lead) başta, kapanış çağrısı (tail) sonda; sığmayan önce tail, sonra lead düşer."""
        head, end = self._fit(count, lead, tail)
        body = self._body(count - _word_count(head) - _word_count(end))
        if body is None:
            return None
        text = " ".join(s for s in (head, *body, end) if s)
        return text if len(text) <= NARRATION_MAX else None

    def _fit(self, count: int, lead: str, tail: str) -> tuple[str, str]:
        head = lead if self._allowed(lead) and _word_count(lead) <= count else ""
        end = tail if self._allowed(tail) else ""
        if _word_count(head) + _word_count(end) > count:
            end = ""
        return head, end

    def _body(self, remaining: int) -> list[str] | None:
        body: list[str] = []
        while remaining > 0:
            sentence = self._pick(remaining, body)
            if sentence is None:
                return None
            body.append(sentence)
            remaining -= _word_count(sentence)
        return body

    def _pick(self, remaining: int, body: list[str]) -> str | None:
        options = self._options(remaining, body)
        if not options:
            return None
        choice = self._rng.choice(options)
        self._used.add(choice)
        return choice

    def _options(self, remaining: int, body: list[str]) -> list[str]:
        """1–3 kelime kaldıysa kısa kapanış; yoksa önce kullanılmamış, sonra herhangi bir cümle."""
        if remaining <= 3:
            return _unused(self._fillers[remaining], body)
        fitting = _unused([s for s in self._pool if _word_count(s) <= remaining], body)
        return _unused(fitting, self._used) or fitting or _unused(self._fillers[3], body)


def _scenes(
    topic: str,
    language: Language,
    target_duration_s: int,
    brand: BrandContext,
    rng: random.Random,
    words: list[str],
) -> list[ScriptScene]:
    """Sahneler: okunur cümleler (K-95), kurulamazsa kısa kelime dizisi (K-21 süresi korunur)."""
    label = _SCENE_LABEL[language]
    writer = _SentenceWriter(language, brand, rng)
    plan = scene_plan(target_duration_s)
    scenes = []
    for index, count in enumerate(plan, start=1):
        lead = _as_sentence(topic) if index == 1 else ""
        tail = _as_sentence(brand.cta or "") if index == len(plan) else ""
        narration = writer.write(count, lead, tail) or (
            " ".join(rng.choice(words) for _ in range(count)) + "."
        )
        visual = f"{brand.business_name} — {label} {index}: {_excerpt(narration)}"[:VISUAL_MAX]
        scenes.append(ScriptScene(narration, visual))
    return scenes


class MockScriptGenerator:
    def __init__(self, faults: FaultInjector) -> None:
        self._faults = faults

    def generate_script(
        self,
        *,
        topic: str,
        language: Language,
        target_duration_s: int,
        brand: BrandContext,
        inspiration: str | None = None,  # mock kullanmaz (konu zaten fikir başlığı + kanca)
    ) -> Script:
        fault = self._faults.text_fault(AdapterKind.SCRIPT)
        if fault is TextFault.INVALID_OUTPUT:
            # FR-06b'ye uymaz: boş başlık ve 2 sahne
            return Script(title="", scenes=(ScriptScene("a", "b"), ScriptScene("c", "d")))

        words = [w for w in _WORDS[language] if not find_violations(w, list(brand.banned_words))]
        if not words:
            raise AdapterInvalidOutput("yasaklı kelimeler dışında kelime kalmadı")
        rng = random.Random(_seed(topic, language, target_duration_s, *_brand_key(brand)))  # noqa: S311 — kriptografik değil
        scenes = _scenes(topic, language, target_duration_s, brand, rng, words)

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
