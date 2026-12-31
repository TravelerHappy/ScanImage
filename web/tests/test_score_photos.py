"""ทดสอบโปรแกรมให้คะแนนภาพถ่ายด้วยโมเดลปลอม"""
import sys
from datetime import datetime
from pathlib import Path

import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent.parent))
import score_photos as s  # noqa: E402
from predictor import OTHER, Model  # noqa: E402

INVOICE, CHEQUE = s.IDS.index("invoice"), s.IDS.index("cheque")


def fake(pick, top=0.9):
    class Fake:
        def prepare(self, image):
            return (image,)

        def answer(self, image):
            i = pick(image)
            return [(1 - top) / 10] * i + [top] + [(1 - top) / 10] * (10 - i)
    return Fake


@pytest.fixture
def models():
    wide = lambda image: CHEQUE if image.width > image.height else INVOICE  # noqa: E731
    return {"a": Model("a", "A", "", fake(wide)), "b": Model("b", "B", "", fake(wide)), "c": Model("c", "C", "", fake(lambda image: OTHER))}


@pytest.fixture
def folder(tmp_path):
    for name, size in {"03_invoice/secret name.jpg": (250, 450), "03_invoice/b.PNG": (450, 250), "cheque/x.jpg": (450, 250), "notes/y.jpg": (9, 9)}.items():
        (tmp_path / name).parent.mkdir(exist_ok=True)
        Image.new("RGB", size, "red").save(tmp_path / name)
    (tmp_path / "cheque" / "z.jpg").write_bytes(b"not a picture")
    (tmp_path / "03_invoice" / "put-photos-here.txt").write_text("x")
    return tmp_path


@pytest.mark.parametrize("name,kind", [("03_invoice", INVOICE), ("invoice", INVOICE), ("06-Cheque ", CHEQUE), ("tax", None), ("scores", None)])
def test_folder_name_gives_the_right_answer(name, kind):
    assert s.class_of(name) == kind


def test_only_photos_in_type_folders_are_used(folder):
    assert [(k, n, f.name) for k, n, f in s.find_photos(folder)] == [(INVOICE, 1, "b.PNG"), (INVOICE, 2, "secret name.jpg"), (CHEQUE, 1, "x.jpg"), (CHEQUE, 2, "z.jpg")]


def test_scores(models, folder):
    rows = s.score(models, s.find_photos(folder), say=lambda line: None)
    overall, by_type, photos = (t[2] for t in s.tables(models, rows))
    assert overall[0] == ["A", "2/3 (67%)", "0/3 (0%)", "1/3 (33%)"]
    assert overall[2] == ["C", "0/3 (0%)", "3/3 (100%)", "0/3 (0%)"]  # ตอบว่าเอกสารอื่น เว็บจึงขึ้นว่าไม่รู้จัก
    assert by_type == [[s.NAMES[INVOICE], "1/2 (50%)", "1/2 (50%)", "0/2 (0%)"], [s.NAMES[CHEQUE], "1/1 (100%)", "1/1 (100%)", "0/1 (0%)"]]
    assert photos[0][2].startswith("ผิด: เช็ค 90%") and photos[3][2] == "เปิดภาพไม่ได้"


def test_report_has_no_file_names(models, folder):
    page, text = s.report(models, s.score(models, s.find_photos(folder), say=lambda line: None), datetime(2027, 1, 2, 9, 5))
    assert "secret" not in page + text and "b.PNG" not in page + text
    assert "จาก 3 ภาพ เปิดไม่ได้ 1 ภาพ" in text and "<img" not in page


def test_heic_photo_opens(tmp_path):
    heif = pytest.importorskip("pillow_heif")
    heif.from_pillow(Image.new("RGB", (640, 480), "red")).save(tmp_path / "a.heic")
    assert s.read(tmp_path / "a.heic").size == (640, 480)


def test_missing_and_empty_folders(tmp_path):
    assert s.main(["", str(tmp_path / "none")]) == 1
    assert s.main(["", str(tmp_path)]) == 1
