"""ทดสอบเว็บโดยใช้โมเดลปลอม จึงตรวจเฉพาะการรับรูปและการตอบ ไม่ใช่ความแม่นยำ"""
import io
import json
import sys
import tempfile
import threading
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
import app as web  # noqa: E402
from limits import Visits  # noqa: E402
from predictor import CLASSES, OTHER, Model, ask_all, level, why_unknown  # noqa: E402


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
    monkeypatch.setattr(web, "visits", Visits(1000, 600))
    return images


def sure_of(index, top):
    rest = (1 - top) / 10
    return [rest] * index + [top] + [rest] * (10 - index)


def _missing():
    raise FileNotFoundError


client = TestClient(web.app)
ROOT = Path(web.__file__).parent.parent


def picture(size=(200, 100), mode="RGB", color="red", format="PNG", **options):
    out = io.BytesIO()
    Image.new(mode, size, color).save(out, format, **options)
    return out.getvalue()


def send(data):
    return client.post("/api/predict", content=data)


def ask(data, model="fake"):
    """คำตอบของโมเดลเดียว"""
    return send(data).json()["answers"][model]


def test_answer_is_sorted_and_complete(seen):
    body = ask(picture())
    assert body["predictions"][0]["id"] == "tax_invoice"
    assert len(body["predictions"]) == len(CLASSES) == 10
    assert sum(p["probability"] for p in body["predictions"]) == pytest.approx(1 - 0.09 / 10)  # ที่เหลือคือ "เอกสารอื่น"
    assert body["level"] == "clear"


def test_low_confidence_is_unknown(seen):
    assert ask(picture((100, 200)))["level"] == "unknown"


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


@pytest.mark.parametrize("top, expected", [(0.9, "unsure"), (0.5, "unsure"), (0.4, "unknown")])
def test_vit_is_judged_by_its_own_confidence(top, expected):
    answers = {"vit": sure_of(3, top), "svm_hog": sure_of(5, 0.8), "rf_hog": sure_of(5, 0.8)}
    assert level(answers, "vit", 0.47) == expected


def test_the_reason_for_unknown():
    answers = {"vit": sure_of(OTHER, 0.9), "svm_hog": sure_of(3, 0.8), "rf_hog": sure_of(5, 0.2)}
    assert [why_unknown(answers, name, 0.4) for name in answers] == ["other", "alone", "low"]


def test_reason_is_sent_only_with_unknown(seen):
    assert ask(picture())["why"] is None
    assert ask(picture((100, 200)))["why"] == "low"


@pytest.mark.parametrize("size, word", [((60, 40), "เล็กเกินไป"), ((2000, 100), "ยาวหรือแคบ"), ((100, 2000), "ยาวหรือแคบ")])
def test_tiny_and_very_long_images_get_a_reason(seen, size, word):
    answer = send(picture(size))
    assert answer.status_code == 400 and word in answer.json()["error"]
    assert not seen


def test_16_bit_grey_png_keeps_its_greys(seen):
    out = io.BytesIO()
    Image.new("I;16", (300, 200), 30000).save(out, "PNG")
    assert send(out.getvalue()).status_code == 200
    assert seen[0].mode == "RGB" and seen[0].getpixel((5, 5)) == (117, 117, 117)


@pytest.mark.parametrize("others", [[OTHER, OTHER], [OTHER, 3], [3, 3]])
def test_other_documents_are_always_unknown(others):
    answers = {"vit": sure_of(OTHER, 0.95), **{f"other{n}": sure_of(i, 0.9) for n, i in enumerate(others)}}
    assert level(answers, "vit", 0.5) == "unknown"


def test_other_is_never_shown_as_a_type(seen, monkeypatch):
    monkeypatch.setattr(web.models["fake"].classifier, "answer", lambda image: sure_of(OTHER, 0.9))
    body = ask(picture())
    assert body["level"] == "unknown"
    assert {p["id"] for p in body["predictions"]} == {c["id"] for c in CLASSES} and len(CLASSES) == 10


def test_kind_of_bill_is_told_only_for_an_invoice(seen, monkeypatch):
    assert ask(picture())["bill"] is None
    monkeypatch.setattr(web.models["fake"].classifier, "answer", lambda image: sure_of(2, 0.9))
    assert ask(picture())["bill"]["th"] == "บิลค่าไฟฟ้า"
    monkeypatch.setattr(web.models["fake"].classifier, "kind", lambda image: "")
    assert ask(picture())["bill"] is None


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
    monkeypatch.setattr(web, "SEND_BYTES", 100)
    assert send(b"x" * 101).status_code == 413
    assert not seen


def test_too_many_pixels(seen, monkeypatch):
    monkeypatch.setattr(web, "MAX_PIXELS", 100)
    assert send(picture()).status_code == 400
    assert not seen


@pytest.mark.parametrize("options", [dict(format="PNG"), dict(format="JPEG"), dict(format="PNG", mode="P", color=1), dict(format="PNG", mode="RGBA", color=(0, 0, 0, 0))])
def test_huge_pictures_are_shrunk_at_once(seen, monkeypatch, options):
    monkeypatch.setattr(web, "KEEP_PIXELS", 10_000)
    assert send(picture((400, 200), **options)).status_code == 200
    width, height = seen[0].size
    assert 9_000 < width * height <= 10_000 and width == pytest.approx(2 * height, abs=2)


def test_phone_pictures_keep_their_size(seen):
    send(picture((4032, 3024), format="JPEG"))
    assert seen[0].size == (4032, 3024)


def test_only_ready_models_answer(seen, monkeypatch):
    assert set(send(picture()).json()["answers"]) == {"fake", "second"}
    monkeypatch.setattr(web, "models", {"missing": Model("missing", "Missing", "", _missing)})
    assert send(picture()).status_code == 503


def test_one_picture_at_a_time_and_a_short_queue(monkeypatch, seen):
    """ส่งพร้อมกัน 12 รูป: ตรวจทีละรูป รับไว้ 8 รูป ที่เหลือได้รับข้อความให้รอ แล้วเว็บกลับมาใช้ได้ตามปกติ"""
    now, most, full = [0], [0], threading.Event()
    real = web.classify

    def slow(data):
        now[0] += 1
        most[0] = max(most[0], now[0])
        full.wait(5)
        now[0] -= 1
        return real(data)

    monkeypatch.setattr(web, "classify", slow)
    with TestClient(web.app) as shared, ThreadPoolExecutor(12) as pool:  # ใช้ event loop เดียวกันทุกคำขอ เหมือนเว็บจริง
        jobs = [pool.submit(shared.post, "/api/predict", content=picture()) for _ in range(12)]
        while sum(j.done() for j in jobs) < 12 - web.MOST_INSIDE:
            pass
        full.set()
        codes = sorted(j.result().status_code for j in jobs)
        assert codes == [200] * web.MOST_INSIDE + [503] * (12 - web.MOST_INSIDE) and most[0] == 1
        assert shared.post("/api/predict", content=picture()).status_code == 200
    assert web.inside == 0


def test_one_visitor_cannot_use_up_the_site(seen, monkeypatch):
    monkeypatch.setattr(web, "visits", Visits(2, 600))
    monkeypatch.setattr(web, "ON_VERCEL", True)
    codes = [client.post("/api/predict", content=picture(), headers={"x-forwarded-for": a}).status_code for a in ("1.1.1.1", "1.1.1.1", "1.1.1.1", "2.2.2.2")]
    assert codes == [200, 200, 429, 200]


def test_visits_are_forgotten_and_never_hold_the_address(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr("limits.time.monotonic", lambda: clock[0])
    visits = Visits(2, 60)
    assert [visits.allow("1.2.3.4") for _ in range(3)] == [True, True, False]
    assert "1.2.3.4" not in repr(visits.seen)
    clock[0] += 61
    assert visits.allow("5.6.7.8") and len(visits.seen) == 1
    assert visits.allow("1.2.3.4")


def test_public_site_settings_match_the_local_site():
    """Vercel ส่งหน้าเว็บเองโดยไม่ผ่าน app.py จึงต้องตั้งค่าความปลอดภัยและรายการไลบรารีไว้อีกที่ ทั้งสองที่ต้องตรงกัน"""
    settings = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    page = client.get("/")
    assert page.status_code == 200 and "ScanImage" in page.text
    for header in settings["headers"][0]["headers"]:
        assert page.headers[header["key"]] == header["value"]
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert project["dependencies"] == (ROOT / "web" / "requirements.txt").read_text().split()


def test_image_never_touches_disk_or_log(seen, monkeypatch, caplog):
    def forbidden(*args, **kwargs):
        raise AssertionError("มีการเขียนไฟล์ชั่วคราว")

    for name in ("TemporaryFile", "NamedTemporaryFile", "SpooledTemporaryFile", "mkstemp"):
        monkeypatch.setattr(tempfile, name, forbidden)
    noise = Image.effect_noise((1000, 1000), 80).convert("RGB")
    out = io.BytesIO()
    noise.save(out, "PNG")
    assert len(out.getvalue()) > 1_000_000
    assert send(out.getvalue()).status_code == 200
    assert "PNG" not in caplog.text


def test_every_real_model_loads_and_answers():
    """ใช้โมเดลจริง: ต้องโหลดได้ครบ และ 10 ประเภทรวมกันได้ไม่เกิน 1 (ส่วนที่เหลือคือ "เอกสารอื่น")"""
    assert all(model.ready for model in web.models.values())
    answers = send(picture((300, 500))).json()["answers"]
    assert set(answers) == {"vit", "svm_hog", "rf_hog"}
    for body in answers.values():
        assert 0 <= sum(p["probability"] for p in body["predictions"]) <= 1.001


def test_answers_match_the_trained_models():
    """ภาพตัวอย่างใน models/check ต้องได้คำตอบเท่ากับที่บันทึกไว้ตอนเทรน"""
    check = ROOT / "models" / "check"
    for file, expected in json.loads((check / "expected.json").read_text()).items():
        with Image.open(check / file) as image:
            answers = ask_all(web.models, image)
        for name, wanted in expected.items():
            assert answers[name][0] == pytest.approx(wanted, abs=2e-3), (file, name)
