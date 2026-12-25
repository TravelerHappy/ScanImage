"""สร้าง models.json และภาพตัวอย่าง 10 ภาพพร้อมคำตอบที่ควรได้ (ใช้ตรวจว่าเว็บให้ผลตรงกับตอนเทรน)
ใช้: python handoff.py <โฟลเดอร์ financial-documents> <โฟลเดอร์โมเดล> [results.json]"""
import json
import shutil
import sys
from importlib.metadata import version
from pathlib import Path

from PIL import Image

from common import CLASSES, read_rows
from predict import MODELS, PAGE_SIZE, STORED_SIZE, Classifier

THAI = ["สลิปโอนเงิน", "ใบเสร็จรับเงิน", "ใบแจ้งหนี้", "ใบกำกับภาษี", "หน้าสมุดบัญชีธนาคาร", "เช็ค",
        "รายการเดินบัญชี", "ใบแจ้งยอดบัตรเครดิต", "สลิปเงินเดือน", "หนังสือรับรองหักภาษี ณ ที่จ่าย (50 ทวิ)"]
ENGLISH = ["Transfer slip", "Receipt", "Invoice", "Tax invoice", "Passbook page", "Cheque",
           "Bank statement", "Credit card statement", "Payslip", "Withholding tax certificate"]
FILES = {"vit": "vit.onnx", "svm_hog": "svm_hog.joblib", "rf_hog": "rf_hog.joblib", "lgbm_hog": "lgbm_hog.joblib"}
NAMES = {"vit": "ViT ขนาดเล็ก", "svm_hog": "SVM + HOG", "rf_hog": "Random Forest + HOG", "lgbm_hog": "LightGBM + HOG"}


def accuracy(scores, split):
    """ความแม่นยำเฉพาะเอกสารใน 10 ประเภท ส่วนเอกสารอื่นวัดแยก เพราะเว็บแสดงว่าไม่รู้จัก ไม่ได้แสดงเป็นประเภท"""
    return scores.get(split, {}).get("accuracy_per_group", {}).get("ten_types")


def main(data, models, results=None):
    models = Path(models)
    scores = json.loads(Path(results).read_text())["models"] if results else {}
    info = {"classes": [{"id": c, "th": t, "en": e} for c, t, e in zip(CLASSES, THAI, ENGLISH)],  # มีแค่ 10 ประเภท ไม่รวม other,
            "orientation_file": "orient.onnx",
            "stored_size": STORED_SIZE, "vit_input_size": PAGE_SIZE,
            "models": {m: {"name": NAMES[m], "file": FILES[m],
                           "test_accuracy": accuracy(scores.get(m, {}), "test"),
                           "unseen_layout_accuracy": accuracy(scores.get(m, {}), "test_unseen_layout"),
                           "ms_per_image": scores.get(m, {}).get("ms_per_image_median")} for m in MODELS},
            "scores_note": "วัดจากภาพสังเคราะห์เท่านั้น ยังไม่เคยวัดกับเอกสารจริง",
            "versions": {p: version(p) for p in ("numpy", "opencv-python-headless", "scikit-image", "scikit-learn", "onnxruntime", "joblib", "lightgbm")}}
    (models / "models.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    check = models / "check"
    check.mkdir(exist_ok=True)
    clfs, expected = {m: Classifier(models, m) for m in MODELS}, {}
    rows = read_rows(data, "val")
    for c in CLASSES:
        src = Path(data) / next(r["file"] for r in rows if r["label"] == c)
        shutil.copy(src, check / f"{c}.jpg")
        img = Image.open(src)
        expected[f"{c}.jpg"] = {m: [round(float(v), 4) for v in k.predict_proba(img)] for m, k in clfs.items()}
    (check / "expected.json").write_text(json.dumps(expected, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:])
