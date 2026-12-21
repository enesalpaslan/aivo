"""T4.2 — Mock metin adaptörleri: deterministik ve SRS kurallarına uygun çıktı."""

import re
from dataclasses import replace
from pathlib import Path

import pytest

from app.adapters.base import (
    AdapterInvalidOutput,
    AdapterKind,
    AdapterTimeout,
    AdapterUnavailable,
    BrandContext,
    Script,
)
from app.adapters.factory import AdapterFactory
from app.adapters.faults import FaultInjector
from app.adapters.mock.text import (
    _TOPIC_TEMPLATES,
    MockCaptionGenerator,
    MockScriptGenerator,
    MockTopicSuggester,
    publish_text,
    scene_plan,
)
from app.config import DEFAULT_PLATFORM_PROFILES, Settings, TextFault, load_platform_profiles
from app.enums import Language, Platform, Sector, Tone
from app.rules.banned_words import find_violations
from app.rules.text import tr_casefold

BRAND = BrandContext(
    business_name="Elif'in Kahvecisi",
    sector=Sector.FOOD_BEVERAGE,
    audience="Kadıköy'de 20–40 yaş kahve severler",
    tone=Tone.FRIENDLY,
    cta="Siparişler için profildeki linke tıklayın",
    banned_words=("ucuz",),
)
TOPIC = "Kış için sıcak çikolata tarifimiz"
PROFILES = load_platform_profiles(DEFAULT_PLATFORM_PROFILES)
HASHTAG = re.compile(r"^#\w{1,49}$")


def _script(faults: FaultInjector, **kw: object) -> Script:
    args: dict[str, object] = {
        "topic": TOPIC,
        "language": Language.TR,
        "target_duration_s": 60,
        "brand": BRAND,
    }
    args.update(kw)
    return MockScriptGenerator(faults).generate_script(**args)  # type: ignore[arg-type]


def assert_valid_script(script: Script, brand: BrandContext = BRAND) -> None:
    """FR-06b + BR-13."""
    assert 1 <= len(script.title) <= 100
    assert 3 <= len(script.scenes) <= 8
    for scene in script.scenes:
        assert 1 <= len(scene.narration) <= 300
        assert 1 <= len(scene.visual_description) <= 200
        assert not find_violations(scene.narration, list(brand.banned_words))


def _words(script: Script) -> int:
    return sum(len(s.narration.split()) for s in script.scenes)


# --- senaryo ---


@pytest.mark.req("FR-06", "C-01")
def test_script_is_deterministic(faults: FaultInjector) -> None:
    assert _script(faults) == _script(faults)


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(
    "change",
    [
        {"topic": "Yeni menümüz geldi, gelin tadın"},
        {"language": Language.EN},
        {"target_duration_s": 61},
        {"brand": replace(BRAND, tone=Tone.INFORMATIVE)},
    ],
)
def test_script_depends_on_input(faults: FaultInjector, change: dict[str, object]) -> None:
    assert _script(faults, **change) != _script(faults)


@pytest.mark.req("FR-06", "BR-02", "BR-04")
@pytest.mark.parametrize("language", list(Language))
@pytest.mark.parametrize("target", [15, 16, 30, 45, 60, 61, 89, 90, 120, 179, 180])
def test_script_valid_and_matches_target(
    faults: FaultInjector, language: Language, target: int
) -> None:
    script = _script(faults, language=language, target_duration_s=target)
    assert_valid_script(script)
    # süre = kelime × 0,4 sn; hedef ≤ süre ≤ hedef + 0,2 sn (K-21), tamsayıyla: 5h ≤ 2k ≤ 5h + 1
    assert 5 * target <= 2 * _words(script) <= 5 * target + 1


@pytest.mark.req("FR-06")
@pytest.mark.parametrize(
    ("target", "scenes"), [(15, 3), (30, 3), (45, 4), (60, 6), (90, 8), (180, 8)]
)
def test_scene_count_follows_target(target: int, scenes: int) -> None:
    plan = scene_plan(target)
    assert len(plan) == scenes
    assert max(plan) - min(plan) <= 1


@pytest.mark.req("FR-06")
def test_title_from_topic_truncated(faults: FaultInjector) -> None:
    assert _script(faults).title == TOPIC
    long = "  " + "k" * 150 + "  "
    assert _script(faults, topic=long).title == "k" * 100
    assert _script(faults, topic="   ").title == BRAND.business_name


@pytest.mark.req("FR-06")
def test_english_scene_label(faults: FaultInjector) -> None:
    visual = _script(faults, language=Language.EN).scenes[0].visual_description
    assert visual.startswith("Elif'in Kahvecisi — scene 1:")


@pytest.mark.req("FR-06", "FR-25")
@pytest.mark.parametrize("language", list(Language))
def test_script_reads_as_sentences(faults: FaultInjector, language: Language) -> None:
    """Deneme modu (K-95): anlatım rastgele kelime yığını değil, büyük harfle başlayan
    noktalı cümlelerden oluşur; ilk sahne konuyla açılır, son sahne kapanış çağrısıyla biter."""
    script = _script(faults, language=language, target_duration_s=30)
    for scene in script.scenes:
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", scene.narration) if s]
        assert all(s[0].isupper() and s[-1] in ".!?" for s in sentences), scene.narration
    assert script.scenes[0].narration.startswith(TOPIC + ".")
    assert script.scenes[-1].narration.endswith(BRAND.cta + ".")
    # rastgele kelime yığını yok: aynı cümle bir sahnede iki kez geçmez
    for scene in script.scenes:
        sentences = re.split(r"(?<=[.!?])\s+", scene.narration)
        assert len(sentences) == len(set(sentences))


@pytest.mark.req("FR-06")
def test_visual_description_not_cut_mid_word(faults: FaultInjector) -> None:
    for scene in _script(faults, target_duration_s=30).scenes:
        excerpt = scene.visual_description.split(": ", 1)[1]
        narration_words = scene.narration.split()
        if excerpt.endswith("…"):
            last = excerpt[:-1].split()[-1]
            assert any(w.rstrip(",.") == last for w in narration_words), excerpt
        else:
            assert excerpt == scene.narration


@pytest.mark.req("FR-06")
def test_script_cta_skipped_when_it_does_not_fit(faults: FaultInjector) -> None:
    brand = replace(BRAND, cta=" ".join(["uzun"] * 40))  # son sahneye sığmaz
    script = _script(faults, brand=brand, target_duration_s=30)
    assert_valid_script(script, brand)
    assert "uzun uzun" not in script.scenes[-1].narration


@pytest.mark.req("BR-13", "FR-15")
def test_script_avoids_brand_banned_words(faults: FaultInjector) -> None:
    brand = replace(BRAND, banned_words=("bu", "bir", "çok", "en", "her", "ılık"))
    script = _script(faults, brand=brand)
    assert_valid_script(script, brand)
    joined = tr_casefold(" ".join(s.narration for s in script.scenes)).split()
    assert not {"bu", "bir", "çok", "en", "her", "ılık"} & set(joined)


@pytest.mark.req("BR-13")
def test_script_raises_when_no_word_left(faults: FaultInjector) -> None:
    letters = "abcçdefgğhıijklmnoöprsştuüvyz"
    with pytest.raises(AdapterInvalidOutput):
        _script(faults, brand=replace(BRAND, banned_words=tuple(letters)))


# --- açıklama ---


def _caption_gen(faults: FaultInjector) -> MockCaptionGenerator:
    return MockCaptionGenerator(faults, PROFILES)


@pytest.mark.req("BR-07", "C-01")
@pytest.mark.parametrize("platform", list(Platform))
def test_caption_valid_for_platform(faults: FaultInjector, platform: Platform) -> None:
    script = _script(faults)
    caption = _caption_gen(faults).generate_caption(script=script, platform=platform, brand=BRAND)
    assert caption == _caption_gen(faults).generate_caption(
        script=script, platform=platform, brand=BRAND
    )
    assert caption.text == TOPIC
    assert caption.hashtags[0] == "#ElifinKahvecisi"
    assert all(HASHTAG.match(t) for t in caption.hashtags)
    assert len({t.casefold() for t in caption.hashtags}) == len(caption.hashtags)
    assert len(publish_text(caption)) <= PROFILES[platform].caption_max_length


@pytest.mark.req("BR-07")
def test_long_title_trimmed_to_youtube_limit(faults: FaultInjector) -> None:
    script = Script(title="Ç" * 100, scenes=_script(faults).scenes)
    gen = _caption_gen(faults)
    yt = gen.generate_caption(script=script, platform=Platform.YOUTUBE_SHORTS, brand=BRAND)
    assert len(publish_text(yt)) <= 100
    assert yt.hashtags == ()
    assert yt.text == "Ç" * 100
    tiktok = gen.generate_caption(script=script, platform=Platform.TIKTOK, brand=BRAND)
    assert tiktok.hashtags == ("#ElifinKahvecisi", "#lezzet", "#tiktok")


@pytest.mark.req("BR-07")
def test_title_longer_than_limit_is_cut(faults: FaultInjector, tmp_path: Path) -> None:
    profiles = dict(PROFILES)
    profiles[Platform.YOUTUBE_SHORTS] = replace(
        profiles[Platform.YOUTUBE_SHORTS], caption_max_length=20, max_hashtags=1
    )
    gen = MockCaptionGenerator(faults, profiles)
    script = Script(title="Bugün kahvede kampanya var", scenes=_script(faults).scenes)
    caption = gen.generate_caption(script=script, platform=Platform.YOUTUBE_SHORTS, brand=BRAND)
    assert caption == type(caption)(text="Bugün kahvede kampan", hashtags=())


@pytest.mark.req("BR-07")
def test_max_hashtags_and_dedupe(faults: FaultInjector) -> None:
    profiles = dict(PROFILES)
    profiles[Platform.TIKTOK] = replace(profiles[Platform.TIKTOK], max_hashtags=1)
    brand = replace(BRAND, business_name="Tiktok")  # #Tiktok ≡ #tiktok
    caption = MockCaptionGenerator(faults, profiles).generate_caption(
        script=_script(faults), platform=Platform.TIKTOK, brand=brand
    )
    assert caption.hashtags == ("#Tiktok",)


@pytest.mark.req("BR-07", "BR-13")
def test_hashtags_skip_banned_and_empty(faults: FaultInjector) -> None:
    brand = replace(BRAND, business_name="'' !!", banned_words=("lezzet",))
    caption = _caption_gen(faults).generate_caption(
        script=_script(faults), platform=Platform.INSTAGRAM_REELS, brand=brand
    )
    assert caption.hashtags == ("#reels",)


@pytest.mark.req("BR-07")
def test_empty_title_falls_back_to_business(faults: FaultInjector) -> None:
    script = Script(title=" ", scenes=_script(faults).scenes)
    caption = _caption_gen(faults).generate_caption(
        script=script, platform=Platform.TIKTOK, brand=BRAND
    )
    assert caption.text == BRAND.business_name


# --- konu önerisi ---


def _topics(faults: FaultInjector, exclude: tuple[str, ...] = (), **kw: object) -> list[str]:
    args: dict[str, object] = {"brand": BRAND, "pillar": "Kahve demleme", "exclude": exclude}
    args.update(kw)
    return MockTopicSuggester(faults).suggest_topics(**args)  # type: ignore[arg-type]


@pytest.mark.req("FR-17", "BR-01")
def test_five_valid_deterministic_topics(faults: FaultInjector) -> None:
    topics = _topics(faults)
    assert topics == _topics(faults)
    assert len(topics) == 5
    assert len(set(topics)) == 5
    assert all(10 <= len(t.strip()) <= 500 for t in topics)
    assert all("Kahve demleme" in t for t in topics)


@pytest.mark.req("FR-17", "BR-15")
def test_excluded_topics_skipped_turkish_case_insensitive(faults: FaultInjector) -> None:
    first = _topics(faults)
    exclude = tuple(f"  {t.replace('i', 'İ').upper()}  " for t in first[:2])
    topics = _topics(faults, exclude=exclude)
    assert len(topics) == 5
    assert not set(first[:2]) & set(topics)


@pytest.mark.req("FR-17")
def test_more_rounds_when_all_templates_excluded(faults: FaultInjector) -> None:
    every = tuple(
        t.format(pillar="Kahve demleme", business=BRAND.business_name) for t in _TOPIC_TEMPLATES
    )
    topics = _topics(faults, exclude=every)
    assert len(topics) == 5
    assert all(t.endswith("(2. bölüm)") for t in topics)


@pytest.mark.req("BR-01")
def test_long_pillar_keeps_topics_within_limit(faults: FaultInjector) -> None:
    topics = _topics(faults, pillar="k" * 600)
    assert all(len(t) <= 500 for t in topics)


# --- hata enjeksiyonu ---


@pytest.mark.req("C-01", "NFR-05", "FR-06")
@pytest.mark.parametrize(
    ("fault", "error"),
    [(TextFault.TIMEOUT, AdapterTimeout), (TextFault.SERVER_ERROR, AdapterUnavailable)],
)
def test_all_text_mocks_raise_injected_errors(
    faults: FaultInjector, fault: TextFault, error: type[Exception]
) -> None:
    script = _script(faults)
    for kind in (AdapterKind.SCRIPT, AdapterKind.CAPTION, AdapterKind.TOPIC):
        faults.set_text(kind, fault)
    with pytest.raises(error):
        _script(faults)
    with pytest.raises(error):
        _caption_gen(faults).generate_caption(script=script, platform=Platform.TIKTOK, brand=BRAND)
    with pytest.raises(error):
        _topics(faults)


@pytest.mark.req("FR-06", "NFR-05")
def test_invalid_output_faults(faults: FaultInjector) -> None:
    script = _script(faults)
    for kind in (AdapterKind.SCRIPT, AdapterKind.CAPTION, AdapterKind.TOPIC):
        faults.set_text(kind, TextFault.INVALID_OUTPUT)
    bad = _script(faults)
    assert bad.title == ""
    assert len(bad.scenes) == 2
    caption = _caption_gen(faults).generate_caption(
        script=script, platform=Platform.TIKTOK, brand=BRAND
    )
    assert caption.text == ""
    assert len(_topics(faults)) == 3


@pytest.mark.req("BR-13", "NFR-05")
def test_banned_word_faults(faults: FaultInjector) -> None:
    script = _script(faults)
    for kind in (AdapterKind.SCRIPT, AdapterKind.CAPTION, AdapterKind.TOPIC):
        faults.set_text(kind, TextFault.BANNED_WORD)
    bad = _script(faults)
    assert find_violations(bad.scenes[0].narration, ["ucuz"])
    assert len(bad.scenes[0].narration) <= 300
    caption = _caption_gen(faults).generate_caption(
        script=script, platform=Platform.TIKTOK, brand=BRAND
    )
    assert find_violations(publish_text(caption), ["ucuz"])
    assert find_violations(_topics(faults)[0], ["ucuz"])


@pytest.mark.req("BR-13")
def test_banned_word_fault_without_banned_words_has_no_effect(faults: FaultInjector) -> None:
    brand = replace(BRAND, banned_words=())
    normal = _script(faults, brand=brand)
    faults.set_text(AdapterKind.SCRIPT, TextFault.BANNED_WORD)
    assert _script(faults, brand=brand) == normal


# --- fabrika ---


@pytest.mark.req("C-01")
def test_factory_returns_mock_text_adapters(settings: Settings) -> None:
    factory = AdapterFactory.from_settings(settings)
    assert isinstance(factory.script_generator(), MockScriptGenerator)
    assert isinstance(factory.caption_generator(), MockCaptionGenerator)
    assert isinstance(factory.topic_suggester(), MockTopicSuggester)
    factory.faults.set_text(AdapterKind.SCRIPT, TextFault.TIMEOUT)
    with pytest.raises(AdapterTimeout):
        factory.script_generator().generate_script(
            topic=TOPIC, language=Language.TR, target_duration_s=30, brand=BRAND
        )
