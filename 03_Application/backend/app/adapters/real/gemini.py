"""Gemini adaptörleri: senaryo, açıklama, konu önerisi ve seslendirme (K-75, CR-02).

Metin adaptörleri JSON şemalı yanıt ister (`responseSchema`), yanıtı ayrıştırır ve
SRS sınırlarına yumuşakça uydurur (uzun alanlar kelime sınırında kısaltılır, fazla
sahne atılır). Kural denetimi yine servis katmanında yapılır (FR-06b, BR-07, BR-13);
uydurulamayan çıktı `AdapterInvalidOutput`, servis hatası `AdapterUnavailable` olur.
Mock'a sessizce düşülmez.

Seslendirme 24 kHz 16 bit mono PCM döner; WAV'a yazılır ve sahneler arasında doğal
bir ara için sonuna kısa bir sessizlik eklenir.
"""

import base64
import binascii
import io
import json
import logging
import math
import re
import time
import wave
from collections.abc import Callable
from pathlib import Path
from typing import Any

from app.adapters.base import (
    AdapterInvalidOutput,
    AdapterUnavailable,
    BrandContext,
    Caption,
    IdeaProposal,
    Script,
    ScriptScene,
    SourceBrief,
    Speech,
    VideoAnalysis,
)
from app.adapters.real.http import HttpClient, raise_for_status
from app.config import PlatformProfile
from app.enums import Language, Platform, Sector, Tone, Voice
from app.rules.caption import is_valid_hashtag
from app.rules.text import tr_casefold

log = logging.getLogger("aivo.adapters.gemini")

API_ROOT = "https://generativelanguage.googleapis.com/v1beta/models"
TEXT_TIMEOUT_S = 25.0  # servis katmanı 30 sn'de keser (FR-06d)
TTS_TIMEOUT_S = 90.0

TITLE_MAX = 100
NARRATION_MAX = 280  # SRS sınırı 300; Gemini'ye pay bırakılır
VISUAL_MAX = 200
MIN_SCENES, MAX_SCENES = 3, 8
SECONDS_PER_SCENE = 8
WORDS_PER_SECOND = 2.3  # Türkçe/İngilizce doğal konuşma hızı (yaklaşık)
TOPIC_COUNT = 5
TOPIC_LENGTH = (10, 500)  # BR-01

PCM_SAMPLE_WIDTH = 2
DEFAULT_SAMPLE_RATE = 24_000
SCENE_PAUSE_S = 0.35

VOICES = {
    Voice.TR_FEMALE: "Kore",
    Voice.EN_FEMALE: "Kore",
    Voice.TR_MALE: "Charon",
    Voice.EN_MALE: "Charon",
}
_LANGUAGE_NAME = {Language.TR: "Türkçe", Language.EN: "İngilizce (English)"}
_PLATFORM_NAME = {
    Platform.YOUTUBE_SHORTS: "YouTube Shorts",
    Platform.TIKTOK: "TikTok",
    Platform.INSTAGRAM_REELS: "Instagram Reels",
}

_STRING = {"type": "STRING"}
# T22.7: kanca, tek renk paleti ve sahne başına çekim tarifi (konu, kamera, ışık). Görsel tanımı
# (SRS 200 karakter) bu alanlardan kurulur; eski biçimdeki `visual_description` de kabul edilir.
SCRIPT_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "title": _STRING,
        "hook": _STRING,
        "palette": _STRING,
        "scenes": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "narration": _STRING,
                    "subject": _STRING,
                    "camera": _STRING,
                    "lighting": _STRING,
                },
                "required": ["narration", "subject", "camera", "lighting"],
            },
        },
    },
    "required": ["title", "hook", "palette", "scenes"],
}
CAPTION_SCHEMA = {
    "type": "OBJECT",
    "properties": {"text": _STRING, "hashtags": {"type": "ARRAY", "items": _STRING}},
    "required": ["text", "hashtags"],
}
TOPICS_SCHEMA = {
    "type": "OBJECT",
    "properties": {"topics": {"type": "ARRAY", "items": _STRING}},
    "required": ["topics"],
}
QUERY_SCHEMA = {
    "type": "OBJECT",
    "properties": {"query": _STRING},
    "required": ["query"],
}


# --- Yardımcılar -------------------------------------------------------------------


def clip(text: str, limit: int) -> str:
    """Boşlukları sadeleştirir; `limit`'i aşarsa son kelime sınırında keser."""
    text = " ".join(str(text).split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    space = cut.rfind(" ")
    return (cut[:space] if space > limit // 2 else cut).rstrip(" ,;:-—")


def _shot_description(scene: dict[str, Any], palette: str) -> str:
    """Konu önce gelir; kırpılırsa kamera/ışık/renk düşer, konu kalır."""
    subject = " ".join(str(scene.get("subject") or "").split())
    if not subject:
        return clip(scene.get("visual_description", ""), VISUAL_MAX)
    details = "; ".join(
        part
        for part in (
            " ".join(str(scene.get("camera") or "").split()),
            " ".join(str(scene.get("lighting") or "").split()),
            f"renkler: {palette}" if palette else "",
        )
        if part
    )
    return clip(f"{subject} — {details}" if details else subject, VISUAL_MAX)


def _phrase_pattern(phrase: str) -> re.Pattern[str]:
    """Büyük/küçük harf ve noktalama farkını yok sayan arama kalıbı (tr_casefold'lu metin için)."""
    words = re.findall(r"\w+", tr_casefold(phrase))
    return re.compile(r"[\W_]*".join(map(re.escape, words)) + r"[^\w\s]*")


def _with_hook(narration: str, hook: str) -> str:
    """İlk sahne kanca cümlesiyle başlar (yoksa eklenir; T22.7)."""
    if not hook or _phrase_pattern(hook).match(tr_casefold(narration)):
        return clip(narration, NARRATION_MAX)
    return clip(f"{hook} {narration}", NARRATION_MAX)


def _with_cta(narration: str, cta: str | None) -> str:
    """Son sahne marka CTA'sıyla biter (yoksa eklenir; CTA sığsın diye anlatım kısaltılır)."""
    if not cta:
        return clip(narration, NARRATION_MAX)
    found = _phrase_pattern(cta).search(tr_casefold(narration))
    if found:
        if len(narration) <= NARRATION_MAX:
            return narration
        # kırpılınca kaybolmasın: çıkarıp sona yeniden eklenir (tr_casefold uzunluğu korur)
        narration = (narration[: found.start()] + narration[found.end() :]).strip()
    cta = clip(cta, NARRATION_MAX // 2)
    room = NARRATION_MAX - len(cta) - 1
    return f"{clip(narration, room)} {cta}".strip()


def scene_count(target_duration_s: int) -> int:
    return min(MAX_SCENES, max(MIN_SCENES, round(target_duration_s / SECONDS_PER_SCENE)))


# İstemlerde arayüzdeki Türkçe adlar kullanılır (İngilizce kod modele anlam kaybettirir; K-119)
SECTOR_NAMES = {
    Sector.FOOD_BEVERAGE: "Kafe ve restoran",
    Sector.RETAIL: "Mağaza ve butik",
    Sector.BEAUTY_CARE: "Güzellik ve bakım",
    Sector.HEALTH_SPORT: "Sağlık ve spor",
    Sector.REAL_ESTATE: "Emlak",
    Sector.EDUCATION: "Eğitim",
    Sector.SERVICE: "Hizmet",
    Sector.OTHER: "Diğer",
}
TONE_NAMES = {
    Tone.FRIENDLY: "Samimi",
    Tone.INFORMATIVE: "Bilgilendirici",
    Tone.ENTERTAINING: "Eğlenceli",
    Tone.PERSUASIVE: "İkna edici",
}


def _brand_lines(brand: BrandContext) -> str:
    lines = [
        f"İşletme adı: {brand.business_name}",
        f"Sektör: {SECTOR_NAMES.get(brand.sector, brand.sector)}",
        f"Hedef kitle: {brand.audience}",
        f"Ton: {TONE_NAMES.get(brand.tone, brand.tone)}",
    ]
    if brand.cta:
        lines.append(f"Harekete geçirici mesaj (CTA): {brand.cta}")
    if brand.banned_words:
        lines.append("Asla kullanılmayacak kelimeler: " + ", ".join(brand.banned_words))
    return "\n".join(lines)


def _attempt_plan(model: str, fallback: str | None) -> tuple[str, ...]:
    """Deneme sırası: model, model (tekrar), varsa farklı yedek model."""
    return (model, model, *((fallback,) if fallback and fallback != model else ()))


def _first_part(data: Any) -> dict[str, Any]:
    try:
        part = data["candidates"][0]["content"]["parts"][0]
    except (KeyError, IndexError, TypeError):
        raise AdapterInvalidOutput("Gemini yanıtında içerik yok") from None
    if not isinstance(part, dict):
        raise AdapterInvalidOutput("Gemini yanıtı beklenen biçimde değil")
    return part


def _as_dict(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise AdapterInvalidOutput("Gemini JSON nesnesi döndürmedi")
    return value


def _str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        raise AdapterInvalidOutput("Gemini liste döndürmedi")
    return [str(item) for item in value if isinstance(item, str | int | float)]


# --- İstemci -------------------------------------------------------------------------


# Geçici hatalar (aşırı yoğunluk, kota) → kısa beklemeyle aynı model bir kez daha, sonra yedek
# model (K-78). Kalıcı hatalar (400/401/403/404) ve zaman aşımı yeniden denenmez.
RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
RETRY_DELAY_S = 1.5


class GeminiClient:
    def __init__(
        self,
        http: HttpClient,
        api_key: str,
        *,
        text_model: str,
        tts_model: str,
        text_fallback_model: str | None = None,
        tts_fallback_model: str | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._http = http
        self._key = api_key
        self.text_models = _attempt_plan(text_model, text_fallback_model)
        self.tts_models = _attempt_plan(tts_model, tts_fallback_model)
        self._sleep = sleep

    def _post(self, models: tuple[str, ...], payload: dict[str, Any], timeout_s: float) -> Any:
        body = json.dumps(payload).encode("utf-8")
        for attempt, model in enumerate(models):
            if attempt:
                self._sleep(RETRY_DELAY_S)
            try:
                resp = self._http.request(
                    "POST",
                    f"{API_ROOT}/{model}:generateContent",
                    headers={"x-goog-api-key": self._key, "Content-Type": "application/json"},
                    body=body,
                    timeout_s=timeout_s,
                )
            except AdapterUnavailable:
                # Bağlantı yanıtsız kapandı (D-013): 503 gibi geçici sayılır; son denemede yükselir
                log.warning("Gemini bağlantısı koptu", extra={"model": model})
                if attempt == len(models) - 1:
                    raise
                continue
            if resp.ok:
                return resp.json()
            log.warning("Gemini hata döndürdü", extra={"status": resp.status, "model": model})
            if resp.status not in RETRY_STATUSES:
                break
        raise_for_status(resp, "Gemini")

    def generate_json(
        self,
        prompt: str,
        schema: dict[str, Any],
        *,
        media_uri: str | None = None,
        timeout_s: float = TEXT_TIMEOUT_S,
    ) -> dict[str, Any]:
        """`media_uri`: istemin önüne eklenen video (YouTube adresi, FR-23d)."""
        media = [{"fileData": {"fileUri": media_uri}}] if media_uri else []
        payload = {
            "contents": [{"role": "user", "parts": [*media, {"text": prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": schema,
                "temperature": 0.8,
            },
        }
        text = _first_part(self._post(self.text_models, payload, timeout_s)).get("text")
        if not isinstance(text, str):
            raise AdapterInvalidOutput("Gemini metin döndürmedi")
        try:
            return _as_dict(json.loads(text))
        except ValueError:
            raise AdapterInvalidOutput("Gemini yanıtı JSON değil") from None

    def generate_speech(self, text: str, voice_name: str) -> tuple[bytes, int]:
        """PCM baytları ve örnekleme hızı."""
        payload = {
            "contents": [{"role": "user", "parts": [{"text": text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_name}}},
            },
        }
        inline = _first_part(self._post(self.tts_models, payload, TTS_TIMEOUT_S)).get("inlineData")
        if not isinstance(inline, dict) or not isinstance(inline.get("data"), str):
            raise AdapterInvalidOutput("Gemini ses döndürmedi")
        try:
            pcm = base64.b64decode(inline["data"], validate=True)
        except (binascii.Error, ValueError):
            raise AdapterInvalidOutput("Gemini sesi çözülemedi") from None
        if pcm[:4] == b"RIFF":  # bazı modeller başlıklı WAV döndürür
            return pcm_from_wav(pcm)
        match = re.search(r"rate=(\d+)", str(inline.get("mimeType", "")))
        return pcm, int(match.group(1)) if match else DEFAULT_SAMPLE_RATE


def pcm_from_wav(data: bytes) -> tuple[bytes, int]:
    """Başlıklı WAV → (16 bit mono PCM, örnekleme hızı); başka biçim `AdapterInvalidOutput`."""
    try:
        with wave.open(io.BytesIO(data)) as wav:
            if (wav.getnchannels(), wav.getsampwidth()) != (1, PCM_SAMPLE_WIDTH):
                raise AdapterInvalidOutput("Gemini sesi beklenen biçimde değil")
            return wav.readframes(wav.getnframes()), wav.getframerate()
    except (wave.Error, EOFError):
        raise AdapterInvalidOutput("Gemini WAV sesi okunamadı") from None


# --- Metin adaptörleri ------------------------------------------------------------


def _inspiration_block(inspiration: str | None) -> str:
    """FR-24(a): trend fikrinden gelen projede senaryo istemine eklenen bağlam."""
    if not inspiration:
        return ""
    return (
        "Bu video popüler kısa videolardan uyarlanmış bir fikre dayanıyor; aşağıdaki "
        "kancayı, sahne taslağını ve ilham alınan videoların neden tuttuğunu kullan, "
        f"ama hiçbir videoyu kopyalama:\n{inspiration}\n"
    )


class GeminiScriptGenerator:
    def __init__(self, client: GeminiClient) -> None:
        self._client = client

    def generate_script(
        self,
        *,
        topic: str,
        language: Language,
        target_duration_s: int,
        brand: BrandContext,
        inspiration: str | None = None,
    ) -> Script:
        scenes = scene_count(target_duration_s)
        words = math.ceil(target_duration_s * WORDS_PER_SECOND)
        prompt = (
            "Bir KOBİ için dikey kısa video (Shorts/Reels/TikTok) senaryosu yaz.\n"
            f"{_brand_lines(brand)}\n"
            f"Konu: {topic}\n"
            + _inspiration_block(inspiration)
            + f"Dil: {_LANGUAGE_NAME[language]} (başlık ve anlatım bu dilde)\n"
            f"Toplam süre yaklaşık {target_duration_s} saniye: tam {scenes} sahne, "
            f"anlatımların toplamı yaklaşık {words} kelime.\n"
            "Kurallar:\n"
            f"- title: en fazla {TITLE_MAX} karakter, dikkat çekici.\n"
            "- hook: videonun ilk 2 saniyesinde söylenecek, en fazla 7 kelimelik kanca cümlesi "
            "(soru, şaşırtıcı bilgi veya cesur bir vaat; 'Merhaba' ile başlama). İlk sahnenin "
            "narration'ı bu cümleyle başlasın.\n"
            f"- narration: seslendirilecek doğal, akıcı cümleler; her sahne en fazla "
            f"{NARRATION_MAX} karakter. Her sahne tek bir fikir anlatsın; son sahne CTA ile "
            "bitsin (CTA verildiyse kelimesi kelimesine, bir kez).\n"
            "- palette: tüm sahnelerde ortak kullanılacak 2–3 renk (markanın sektörüne ve "
            "tonuna uygun, ör. 'sıcak kehribar, krem, koyu ahşap').\n"
            "- subject: sahnede görünecek somut konu ve ortam, en fazla 90 karakter (ör. "
            "'barista latte sanatı yaparken, ahşap tezgâh'). Kişi varsa yüzü net olmasın; "
            "görselde yazı, logo veya tabela olmasın.\n"
            "- camera: kamera açısı ve çekim ölçeği, en fazla 30 karakter (ör. 'yakın çekim, "
            "üstten', 'geniş açı', 'makro'); art arda sahnelerde aynı açıyı tekrarlama.\n"
            "- lighting: ışık ve atmosfer, en fazla 30 karakter (ör. 'sabah pencere ışığı').\n"
            "- Emoji, hashtag ve sahne numarası yazma.\n"
            "- Türkçe metinlerde Türkçe karakterleri (ç, ğ, ı, İ, ö, ş, ü) eksiksiz kullan."
        )
        data = self._client.generate_json(prompt, SCRIPT_SCHEMA)
        raw_scenes = data.get("scenes")
        if not isinstance(raw_scenes, list):
            raise AdapterInvalidOutput("senaryoda sahne listesi yok")
        palette = " ".join(str(data.get("palette") or "").split())
        hook = " ".join(str(data.get("hook") or "").split())
        items = [s for s in raw_scenes[:MAX_SCENES] if isinstance(s, dict)]
        narrations = [" ".join(str(s.get("narration", "")).split()) for s in items]
        if narrations:
            narrations[0] = _with_hook(narrations[0], hook)
            narrations[-1] = _with_cta(narrations[-1], brand.cta)
        parsed = [
            ScriptScene(clip(text, NARRATION_MAX), _shot_description(s, palette))
            for text, s in zip(narrations, items, strict=True)
        ]
        title = clip(str(data.get("title") or topic), TITLE_MAX)
        return Script(title=title, scenes=tuple(parsed))


MIN_CAPTION_ROOM = 40  # hashtag'ler açıklamaya en az bu kadar yer bırakır


def fit_caption(text: str, tags: list[str], max_length: int) -> Caption:
    """Yayın metni sınırına sığdırır: hashtag'ler açıklamaya yer kalmayacaksa sondan atılır,
    sonra açıklama kelime sınırında kısaltılır."""
    room_needed = min(MIN_CAPTION_ROOM, max_length // 2)
    while tags and max_length - len(" ".join(("", *tags))) < room_needed:
        tags.pop()
    room = max_length - len(" ".join(("", *tags)))
    return Caption(text=clip(text, room) or text[:1], hashtags=tuple(tags))


def clean_hashtags(raw: list[str], limit: int) -> list[str]:
    """`#` ekler, geçersiz ve (Türkçe kurallı) tekrarlananları atar, sayıyı sınırlar."""
    tags: list[str] = []
    seen: set[str] = set()
    for item in raw:
        tag = "#" + re.sub(r"[^\w]", "", item.strip().lstrip("#"))
        key = tr_casefold(tag)
        if is_valid_hashtag(tag) and key not in seen:
            tags.append(tag)
            seen.add(key)
    return tags[:limit]


class GeminiCaptionGenerator:
    def __init__(self, client: GeminiClient, profiles: dict[Platform, PlatformProfile]) -> None:
        self._client = client
        self._profiles = profiles

    def generate_caption(
        self, *, script: Script, platform: Platform, brand: BrandContext
    ) -> Caption:
        profile = self._profiles[platform]
        story = " ".join(s.narration for s in script.scenes)
        prompt = (
            f"{_PLATFORM_NAME[platform]} için video açıklaması ve hashtag'ler yaz.\n"
            f"{_brand_lines(brand)}\n"
            f"Video başlığı: {script.title}\nVideo metni: {story}\n"
            "Kurallar:\n"
            f"- text: kısa, ilgi çekici açıklama; hashtag'lerle birlikte toplam en fazla "
            f"{profile.caption_max_length} karakter. Hashtag'leri text içine yazma.\n"
            f"- hashtags: en fazla {profile.max_hashtags} adet, '#' ile başlayan, boşluksuz, "
            "yalnızca harf/rakam/alt çizgi.\n"
            "- Türkçe metinlerde Türkçe karakterleri (ç, ğ, ı, İ, ö, ş, ü) eksiksiz kullan."
        )
        data = self._client.generate_json(prompt, CAPTION_SCHEMA)
        text = " ".join(str(data.get("text", "")).split())
        if not text:
            raise AdapterInvalidOutput("açıklama boş")
        tags = clean_hashtags(_str_list(data.get("hashtags", [])), profile.max_hashtags)
        return fit_caption(text, tags, profile.caption_max_length)


class GeminiTopicSuggester:
    def __init__(self, client: GeminiClient) -> None:
        self._client = client

    def suggest_topics(
        self, *, brand: BrandContext, pillar: str, exclude: tuple[str, ...]
    ) -> list[str]:
        avoid = "\n".join(f"- {e}" for e in exclude[:50])
        prompt = (
            f"Bir KOBİ'nin kısa video serisi için {TOPIC_COUNT + 3} farklı video konusu öner.\n"
            f"{_brand_lines(brand)}\n"
            f"Seri teması: {pillar}\n"
            + (f"Şu konuları tekrar etme:\n{avoid}\n" if avoid else "")
            + f"Her konu tek cümle, {TOPIC_LENGTH[0]}–120 karakter, Türkçe."
        )
        data = self._client.generate_json(prompt, TOPICS_SCHEMA)
        excluded = {tr_casefold(e.strip()) for e in exclude}
        topics: list[str] = []
        for raw in _str_list(data.get("topics", [])):
            topic = clip(raw, TOPIC_LENGTH[1])
            key = tr_casefold(topic)
            if len(topic) >= TOPIC_LENGTH[0] and key not in excluded:
                excluded.add(key)
                topics.append(topic)
        if not topics:
            raise AdapterInvalidOutput("geçerli konu önerisi yok")
        return topics[:TOPIC_COUNT]


# --- Seslendirme -------------------------------------------------------------------


def write_wav(path: Path, pcm: bytes, sample_rate: int, pause_s: float = SCENE_PAUSE_S) -> float:
    """Mono 16 bit WAV yazar (sonuna sessizlik ekler); süreyi saniye olarak döner."""
    pcm = pcm[: len(pcm) - len(pcm) % PCM_SAMPLE_WIDTH]
    silence = b"\x00" * PCM_SAMPLE_WIDTH * int(sample_rate * pause_s)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(PCM_SAMPLE_WIDTH)
        wav.setframerate(sample_rate)
        wav.writeframes(pcm + silence)
    frames = (len(pcm) + len(silence)) // PCM_SAMPLE_WIDTH
    return round(frames / sample_rate, 2)


class GeminiSpeechSynthesizer:
    def __init__(self, client: GeminiClient) -> None:
        self._client = client

    def synthesize(self, *, text: str, voice: Voice, output_path: Path) -> Speech:
        pcm, rate = self._client.generate_speech(text, VOICES[voice])
        if len(pcm) < PCM_SAMPLE_WIDTH:
            raise AdapterInvalidOutput("Gemini boş ses döndürdü")
        duration = write_wav(output_path, pcm, rate)
        return Speech(path=output_path, duration_s=duration)


# --- Trend videosu analizi (FR-23d, K-115) --------------------------------------------

ANALYSIS_TIMEOUT_S = 120.0  # video izlenerek analiz edilir; metinden uzun sürer
ANALYSIS_LIMIT = 300
ANALYSIS_KEYS = ("topic", "hook", "style", "visual", "why")
_ANALYSIS_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "topic": {"type": "STRING", "description": "Videonun konusu"},
        "hook": {"type": "STRING", "description": "İlk 3 saniyedeki açılış (kanca)"},
        "style": {"type": "STRING", "description": "Anlatım biçimi"},
        "visual": {"type": "STRING", "description": "Görsel üslup: çekim, ışık, kurgu"},
        "why": {"type": "STRING", "description": "İzleyicinin neden ilgi gösterdiği"},
    },
    "required": list(ANALYSIS_KEYS),
}


def youtube_watch_url(url: str) -> str:
    """Shorts adresi → izleme adresi (Gemini YouTube girdisi izleme adresini bekler)."""
    match = re.match(r"^https://(?:www\.)?youtube\.com/shorts/([\w-]+)", url)
    return f"https://www.youtube.com/watch?v={match.group(1)}" if match else url


class GeminiVideoAnalyzer:
    def __init__(self, client: GeminiClient) -> None:
        self._client = client

    def analyze_video(self, *, video_url: str, brand: BrandContext) -> VideoAnalysis:
        prompt = (
            "Bu kısa videoyu izle ve neden ilgi gördüğünü bir sosyal medya uzmanı gibi analiz et. "
            "Analiz, aşağıdaki işletmenin kendi videosuna fikir almak için kullanılacak.\n"
            f"Sektör: {SECTOR_NAMES.get(brand.sector, brand.sector)}\n"
            f"Hedef kitle: {brand.audience}\n"
            "Her alanı Türkçe, somut ve en fazla 2 cümle (en çok 300 karakter) yaz. "
            "Kişi, kanal veya marka adı verme; ne yapıldığını anlat."
        )
        data = self._client.generate_json(
            prompt,
            _ANALYSIS_SCHEMA,
            media_uri=youtube_watch_url(video_url),
            timeout_s=ANALYSIS_TIMEOUT_S,
        )
        fields = {key: clip(str(data.get(key) or ""), ANALYSIS_LIMIT) for key in ANALYSIS_KEYS}
        if any(not value.strip() for value in fields.values()):
            raise AdapterInvalidOutput("Gemini analizinde boş alan var")
        return VideoAnalysis(**fields)


# --- Trend araştırması ve fikir uyarlama (FR-23b, e; K-116) ---------------------------

_QUERIES_SCHEMA = {
    "type": "OBJECT",
    "properties": {"queries": {"type": "ARRAY", "items": _STRING}},
    "required": ["queries"],
}
_IDEAS_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "ideas": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "title": _STRING,
                    "hook": _STRING,
                    "outline": {"type": "ARRAY", "items": _STRING},
                    "source_ids": {"type": "ARRAY", "items": _STRING},
                },
                "required": ["title", "hook", "outline", "source_ids"],
            },
        }
    },
    "required": ["ideas"],
}
IDEA_LIMITS = {"title": 100, "hook": 200, "outline_item": 200, "outline_max": 8}


def _source_lines(sources: list[SourceBrief]) -> str:
    return "\n".join(
        f"[{s.video_id}] {s.title}\n  Konu: {s.analysis.topic}; Kanca: {s.analysis.hook}; "
        f"Anlatım: {s.analysis.style}; Görsel: {s.analysis.visual}; Neden tuttu: {s.analysis.why}"
        for s in sources
    )


def _proposal(item: Any) -> IdeaProposal:
    data = _as_dict(item)
    outline = [clip(o, IDEA_LIMITS["outline_item"]) for o in _str_list(data.get("outline", []))]
    return IdeaProposal(
        title=clip(str(data.get("title", "")), IDEA_LIMITS["title"]),
        hook=clip(str(data.get("hook", "")), IDEA_LIMITS["hook"]),
        outline=tuple(o for o in outline if o)[: IDEA_LIMITS["outline_max"]],
        source_ids=tuple(_str_list(data.get("source_ids", []))),
    )


class GeminiTrendWriter:
    def __init__(self, client: GeminiClient) -> None:
        self._client = client

    def research_queries(self, *, brand: BrandContext) -> list[str]:
        prompt = (
            "Bir işletme YouTube Shorts'ta kendi sektöründe ilgi gören kısa videoları bulmak "
            "istiyor. YouTube'da aranacak 5 farklı Türkçe arama ifadesi üret.\n"
            f"Sektör: {SECTOR_NAMES.get(brand.sector, brand.sector)}\n"
            f"Hedef kitle: {brand.audience}\n"
            "Her ifade 2–4 kelime olsun ve bir içerik konusunu anlatsın (ör. tarif, ipucu, "
            "kamera arkası, önce-sonra); izleyicilerin izlediği türden videoları bulsun. "
            "Şehir, semt, marka veya işletme adı kullanma."
        )
        data = self._client.generate_json(prompt, _QUERIES_SCHEMA)
        return [" ".join(q.split()) for q in _str_list(data.get("queries", [])) if q.strip()]

    def adapt_ideas(
        self,
        *,
        brand: BrandContext,
        sources: list[SourceBrief],
        count: int,
        rejected: tuple[str, ...] = (),
    ) -> list[IdeaProposal]:
        avoid = "\n".join(f"- {r}" for r in rejected)
        prompt = (
            "Aşağıdaki popüler kısa videoların analizlerinden yararlanarak bu işletme için "
            f"{count} özgün kısa video fikri üret. Fikirler videoları kopyalamasın; "
            "neden tuttuklarını işletmenin kendi ürün ve hizmetine uyarlasın.\n\n"
            f"{_brand_lines(brand)}\n\nKaynak videolar:\n{_source_lines(sources)}\n\n"
            "Her fikir için: başlık (en çok 100 karakter, kaynak başlıklardan farklı), kanca "
            "(ilk 3 saniyede söylenecek tek cümle, en çok 200 karakter), 3–6 maddelik sahne "
            "taslağı (her madde en çok 200 karakter) ve yararlandığın kaynakların köşeli "
            "parantezdeki kimlikleri (source_ids). Doğal, günlük ve yazım hatasız "
            "Türkçe yaz; İngilizce kelime kullanma (basic, vlog gibi). "
            "Başka marka, kanal veya kişi adı kullanma."
            + (
                f"\nŞu fikirler kurallara uymadığı için reddedildi, tekrarlama:\n{avoid}"
                if avoid
                else ""
            )
        )
        data = self._client.generate_json(prompt, _IDEAS_SCHEMA)
        items = data.get("ideas")
        if not isinstance(items, list):
            raise AdapterInvalidOutput("Gemini fikir listesi döndürmedi")
        return [_proposal(item) for item in items]
