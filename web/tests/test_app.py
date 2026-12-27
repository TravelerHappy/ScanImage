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
from predictor import CLASSES, OTHER, Model, level  # noqa: E402


@pytest.fixture
def seen(monkeypatch):
    """ใส่โมเดลปลอม และคืนรายการรูปที่โมเดลได้รับ"""
    images = []

    class Fake:
        def prepare(self, image):
            images.append(image)
            return (image,)

        def answer(self, image):
            return sure_of(3, 0.91 if image.width >= image.height else 0.19)

        def kind(self, image):
            return "power"

    monkeypatch.setattr(web, "models", {
        "fake": Model("fake", "Fake", "", Fake, threshold=0.5),
        "second": Model("second", "Second", "", Fake),
        "missing": Model("missing", "Missing", "", _missing),
    })
    return images


def sure_of(index, top):
    rest = (1 - top) / 10
    return [rest] * index + [top] + [rest] * (10 - index)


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
    assert sum(p["probability"] for p in body["predictions"]) == pytest.approx(1 - 0.09 / 10)  # ที่เหลือคือ "เอกสารอื่น"
    assert body["level"] == "clear"


def test_low_confidence_is_unknown(seen):
    assert send(picture((100, 200))).json()["level"] == "unknown"


def test_image_is_prepared_once_for_all_models(seen):
    send(picture())
    assert len(seen) == 1


@pytest.mark.parametrize("top, others, expected", [
    (0.9, [3, 3], "clear"), (0.9, [3, 5], "unsure"), (0.9, [5, 6], "unknown"), (0.9, [5, 5], "unknown"),
    (0.3, [3, 3], "unknown"), (0.9, [], "clear"),
])
def test_level(top, others, expected):
    answers = {"svm_hog": sure_of(3, top), **{f"other{n}": sure_of(i, 0.8) for n, i in enumerate(others)}}
    assert level(answers, "svm_hog", 0.5) == expected


@pytest.mark.parametrize("chosen, vit_top, expected", [
    ("svm_hog", 0.9, "unknown"), ("rf_hog", 0.9, "unknown"), ("svm_hog", 0.6, "unsure"), ("rf_hog", 0.6, "unsure"),
])
def test_hog_models_agreeing_is_weak_when_vit_is_sure_of_another(chosen, vit_top, expected):
    answers = {"vit": sure_of(1, vit_top), "svm_hog": sure_of(3, 0.8), "rf_hog": sure_of(3, 0.8)}
    assert level(answers, chosen, 0.5) == expected


def test_vit_and_one_other_agreeing_is_still_unsure():
    answers = {"vit": sure_of(3, 0.9), "svm_hog": sure_of(3, 0.8), "rf_hog": sure_of(5, 0.9)}
    assert level(answers, "vit", 0.5) == level(answers, "svm_hog", 0.5) == "unsure"


@pytest.mark.parametrize("others", [[OTHER, OTHER], [OTHER, 3], [3, 3]])
def test_other_documents_are_always_unknown(others):
    answers = {"vit": sure_of(OTHER, 0.95), **{f"other{n}": sure_of(i, 0.9) for n, i in enumerate(others)}}
    assert level(answers, "vit", 0.5) == "unknown"


def test_other_is_never_shown_as_a_type(seen, monkeypatch):
    monkeypatch.setattr(web.models["fake"].classifier, "answer", lambda image: sure_of(OTHER, 0.9))
    body = send(picture()).json()
    assert body["level"] == "unknown"
    assert {p["id"] for p in body["predictions"]} == {c["id"] for c in CLASSES} and len(CLASSES) == 10


def test_kind_of_bill_is_told_only_for_an_invoice(seen, monkeypatch):
    assert send(picture()).json()["bill"] is None
    monkeypatch.setattr(web.models["fake"].classifier, "answer", lambda image: sure_of(2, 0.9))
    assert send(picture()).json()["bill"]["th"] == "บิลค่าไฟฟ้า"
    monkeypatch.setattr(web.models["fake"].classifier, "kind", lambda image: "")
    assert send(picture()).json()["bill"] is None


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
    """ใช้โมเดลจริง: ต้องโหลดได้ครบ และ 10 ประเภทรวมกันได้ไม่เกิน 1 (ส่วนที่เหลือคือ "เอกสารอื่น")"""
    for name, model in web.models.items():
        assert model.ready, name
        body = send(picture((300, 500)), name).json()
        assert 0 <= sum(p["probability"] for p in body["predictions"]) <= 1.001
