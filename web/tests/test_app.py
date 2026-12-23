"""ทดสอบเว็บโดยใช้โมเดลปลอม จึงตรวจเฉพาะการรับรูปและการตอบ ไม่ใช่ความแม่นยำ"""
import io
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
import app as web  # noqa: E402
from predictor import CLASSES, Model  # noqa: E402


@pytest.fixture
def seen(monkeypatch):
    """ใส่โมเดลปลอม และคืนรายการรูปที่โมเดลได้รับ"""
    images = []

    def predict(image):
        images.append(image)
        sure = image.width >= image.height
        top = 0.91 if sure else 0.19
        return [(1 - top) / 9] * 3 + [top] + [(1 - top) / 9] * 6

    monkeypatch.setitem(web.models, "fake", Model("fake", "Fake", "", lambda: predict, threshold=0.5))
    monkeypatch.setitem(web.models, "missing", Model("missing", "Missing", "", _missing))
    return images


def _missing():
    raise FileNotFoundError


client = TestClient(web.app)


def picture(size=(200, 100), mode="RGB", color="red", format="PNG", **options):
    out = io.BytesIO()
    Image.new(mode, size, color).save(out, format, **options)
    return out.getvalue()


def send(data, model="fake"):
    return client.post(f"/api/predict?model={model}", content=data)


def test_answer_is_sorted_and_complete(seen):
    body = send(picture()).json()
    assert body["predictions"][0]["id"] == "tax_invoice"
    assert len(body["predictions"]) == len(CLASSES) == 10
    assert sum(p["probability"] for p in body["predictions"]) == pytest.approx(1)
    assert body["low_confidence"] is False


def test_low_confidence_is_flagged(seen):
    assert send(picture((100, 200))).json()["low_confidence"] is True


def test_phone_rotation_is_applied(seen):
    exif = Image.Exif()
    exif[0x0112] = 6
    send(picture((200, 100), format="JPEG", exif=exif))
    assert seen[0].size == (100, 200)


def test_transparent_becomes_white_paper(seen):
    send(picture(mode="RGBA", color=(0, 0, 0, 0)))
    assert seen[0].mode == "RGB" and seen[0].getpixel((0, 0)) == (255, 255, 255)


@pytest.mark.parametrize("data", [b"", b"not an image", b"%PDF-1.7", picture()[:60], picture(format="GIF")])
def test_bad_files_get_a_message(seen, data):
    response = send(data)
    assert response.status_code == 400 and response.json()["error"]
    assert not seen


def test_too_large(seen, monkeypatch):
    monkeypatch.setattr(web, "MAX_BYTES", 100)
    assert send(b"x" * 101).status_code == 413
    monkeypatch.undo()


def test_too_many_pixels(seen, monkeypatch):
    monkeypatch.setattr(web, "MAX_PIXELS", 100)
    assert send(picture()).status_code == 400
    assert not seen


def test_missing_and_unknown_models_never_answer(seen):
    assert send(picture(), "missing").status_code == 503
    assert send(picture(), "nope").status_code == 404


def test_image_never_touches_disk_or_log(seen, monkeypatch, caplog):
    def forbidden(*args, **kwargs):
        raise AssertionError("มีการเขียนไฟล์ชั่วคราว")

    for name in ("TemporaryFile", "NamedTemporaryFile", "SpooledTemporaryFile", "mkstemp"):
        monkeypatch.setattr(tempfile, name, forbidden)
    noise = Image.effect_noise((1500, 1500), 80).convert("RGB")
    out = io.BytesIO()
    noise.save(out, "PNG")
    assert len(out.getvalue()) > 1_000_000
    assert send(out.getvalue()).status_code == 200
    assert "PNG" not in caplog.text


def test_every_real_model_loads_and_answers():
    """ใช้โมเดลจริง: ต้องโหลดได้ครบ และตอบความน่าจะเป็นที่รวมกันได้ 1"""
    for name, model in web.models.items():
        assert model.ready, name
        body = send(picture((300, 500)), name).json()
        assert sum(p["probability"] for p in body["predictions"]) == pytest.approx(1, abs=1e-3)
