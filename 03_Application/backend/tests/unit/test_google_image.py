"""T22.2 — Google görsel adaptörü (FR-20(a), K-96). Sahte HTTP; testler ağa çıkmaz."""

import base64
import io
import json
from pathlib import Path
from typing import Any

import pytest
from PIL import Image

from app.adapters.base import AdapterInvalidOutput, AdapterUnavailable
from app.adapters.real.google_image import (
    API_REVISION,
    INTERACTIONS_URL,
    GoogleImageProvider,
    build_prompt,
    simplify,
)
from app.adapters.real.http import HttpResponse
from app.enums import VisualStyle
from tests.unit.test_real_adapters import FakeHttp

KEY = "test-google-key"
MODEL = "gemini-3.1-flash-image"
DESCRIPTION = "Moda Kahve vitrininde dumanı tüten sıcak çikolata ve yanında kurabiye, akşam ışığı"


def _jpeg(size: tuple[int, int] = (768, 1376)) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", size, (200, 120, 60)).save(buf, "JPEG")
    return buf.getvalue()


def _image_response(
    data: bytes | None = None, *, extra_steps: list[Any] | None = None
) -> HttpResponse:
    encoded = base64.b64encode(data if data is not None else _jpeg()).decode()
    steps = [
        *(extra_steps or []),
        {
            "type": "model_output",
            "content": [{"type": "image", "mime_type": "image/jpeg", "data": encoded}],
        },
    ]
    return HttpResponse(200, json.dumps({"steps": steps}).encode())


NO_IMAGE = HttpResponse(
    200,
    json.dumps(
        {"steps": [{"type": "model_output", "content": [{"type": "text", "text": "x"}]}]}
    ).encode(),
)


def _provider(http: FakeHttp) -> GoogleImageProvider:
    return GoogleImageProvider(http, api_key=KEY, model=MODEL)


def _body(call: dict[str, Any]) -> dict[str, Any]:
    data = json.loads(call["body"])
    assert isinstance(data, dict)
    return data


@pytest.mark.req("FR-20", "C-09")
def test_generates_vertical_image_and_writes_full_frame(tmp_path: Path) -> None:
    http = FakeHttp(_image_response())
    out = _provider(http).get_visual(
        description=DESCRIPTION, style=VisualStyle.REALISTIC, output_path=tmp_path / "s1.png"
    )
    with Image.open(out) as img:
        assert img.size == (1080, 1920)
        assert img.format == "PNG"
    (call,) = http.calls
    assert call["method"] == "POST"
    assert call["url"] == INTERACTIONS_URL
    assert call["headers"]["x-goog-api-key"] == KEY
    assert call["headers"]["Api-Revision"] == API_REVISION
    body = _body(call)
    assert body["model"] == MODEL
    assert body["response_format"] == {"type": "image", "aspect_ratio": "9:16", "image_size": "1K"}
    assert DESCRIPTION in body["input"]
    assert KEY not in call["url"]


@pytest.mark.req("FR-20")
def test_prompt_asks_for_style_and_forbids_text_in_image() -> None:
    prompts = {style: build_prompt(DESCRIPTION, style) for style in VisualStyle}
    assert len(set(prompts.values())) == len(VisualStyle)
    for prompt in prompts.values():
        assert "9:16" in prompt
        assert "no text" in prompt.lower()
        assert DESCRIPTION in prompt


@pytest.mark.req("FR-20")
def test_rejected_scene_is_retried_once_with_simplified_description(tmp_path: Path) -> None:
    http = FakeHttp(NO_IMAGE, _image_response())
    _provider(http).get_visual(
        description=DESCRIPTION, style=VisualStyle.ILLUSTRATION, output_path=tmp_path / "s.png"
    )
    first, second = (_body(c)["input"] for c in http.calls)
    assert first != second
    assert simplify(DESCRIPTION) in second
    assert DESCRIPTION not in second


@pytest.mark.req("FR-20")
def test_rejected_twice_is_invalid_output(tmp_path: Path) -> None:
    http = FakeHttp(NO_IMAGE, NO_IMAGE)
    with pytest.raises(AdapterInvalidOutput):
        _provider(http).get_visual(
            description=DESCRIPTION, style=VisualStyle.MINIMAL, output_path=tmp_path / "s.png"
        )
    assert len(http.calls) == 2
    assert not (tmp_path / "s.png").exists()


@pytest.mark.req("FR-20")
def test_simplify_keeps_first_words_of_first_sentence() -> None:
    long = (
        "Kadın müşteri saçını boyatıyor, kuaför fırçayla boya sürüyor. Arkada ayna ve ışıklar var."
    )
    simple = simplify(long)
    assert simple.startswith("Kadın müşteri saçını boyatıyor")
    assert "Arkada" not in simple
    assert len(simple.split()) <= 8
    assert simplify("   ") == ""


@pytest.mark.req("FR-20", "NFR-03")
@pytest.mark.parametrize("status", [400, 429, 500, 503])
def test_http_error_is_unavailable_without_leaking_key(tmp_path: Path, status: int) -> None:
    http = FakeHttp(HttpResponse(status, b'{"error": {"message": "x"}}'))
    with pytest.raises(AdapterUnavailable) as exc:
        _provider(http).get_visual(
            description=DESCRIPTION, style=VisualStyle.REALISTIC, output_path=tmp_path / "s.png"
        )
    assert KEY not in str(exc.value)
    assert len(http.calls) == 1  # servis hatası reddedilme değildir, yeniden denenmez


@pytest.mark.req("FR-20")
@pytest.mark.parametrize(
    "response",
    [
        HttpResponse(200, b"not json"),
        HttpResponse(
            200,
            json.dumps(
                {"steps": [{"type": "model_output", "content": [{"type": "image", "data": "@@@"}]}]}
            ).encode(),
        ),
        _image_response(b"not an image at all"),
    ],
)
def test_broken_image_payload_is_invalid_output(tmp_path: Path, response: HttpResponse) -> None:
    with pytest.raises(AdapterInvalidOutput):
        _provider(FakeHttp(response)).get_visual(
            description=DESCRIPTION, style=VisualStyle.REALISTIC, output_path=tmp_path / "s.png"
        )


@pytest.mark.req("FR-20")
def test_only_model_output_images_are_used(tmp_path: Path) -> None:
    thought = {"type": "thought", "content": [{"type": "image", "data": "@@@"}]}
    http = FakeHttp(_image_response(extra_steps=[thought, "garbage"]))
    out = _provider(http).get_visual(
        description=DESCRIPTION, style=VisualStyle.REALISTIC, output_path=tmp_path / "s.png"
    )
    assert out.is_file()


@pytest.mark.req("FR-20")
def test_prompt_follows_shot_details_and_simplify_keeps_subject() -> None:
    """T22.8: T22.7 biçimindeki tarif (konu — kamera; ışık; renkler) istemde uygulanır."""
    shot = "barista latte dökerken — yakın çekim, üstten; sabah ışığı; renkler: krem, kehribar"
    prompt = build_prompt(shot, VisualStyle.REALISTIC)
    assert "camera angle, lighting and colours" in prompt
    assert simplify(shot) == "barista latte dökerken"
