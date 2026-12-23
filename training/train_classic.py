"""เทรน SVM + HOG และ Random Forest + HOG
ใช้: python train_classic.py <โฟลเดอร์ financial-documents> <โฟลเดอร์เก็บโมเดล>"""
import sys
import time
from pathlib import Path

import joblib
from sklearn.calibration import CalibratedClassifierCV
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.svm import SVC

from common import load_split
from hog_features import HOG_CONFIG, hog_many


def build_models():
    return {
        # PCA ย่อตัวเลข HOG 1,764 ตัวเหลือ 300 ตัว ทำให้ SVM เร็วขึ้น แล้วใช้ SVM 10 ตัว ตัวละประเภท ("ใช่ประเภทนี้หรือไม่")
        # SVM ไม่มีค่าความมั่นใจในตัว จึงใช้ temperature scaling แปลงคะแนนเป็นความน่าจะเป็น (คำนวณจากชุด train เท่านั้น)
        "svm_hog": CalibratedClassifierCV(
            make_pipeline(PCA(300, svd_solver="randomized", random_state=0), OneVsRestClassifier(SVC(C=10, gamma="scale"))),
            method="temperature", cv=3, ensemble=False),
        "rf_hog": RandomForestClassifier(500, max_features="sqrt", min_samples_leaf=2, n_jobs=-1, random_state=0),
    }


def main(data, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    feats = {}
    for split in ("train", "val"):
        images, y, _ = load_split(data, split, HOG_CONFIG["size"], paper=True)
        feats[split] = hog_many(images, **HOG_CONFIG), y
    for name, model in build_models().items():
        t = time.time()
        model.fit(*feats["train"])
        print(f"{name}: train {time.time() - t:.1f}s  val accuracy {model.score(*feats['val']):.3f}", flush=True)
        if name == "rf_hog":
            model.n_jobs = 1  # ตอบทีละภาพใช้คอร์เดียวเร็วกว่า
        joblib.dump({"model": model, "hog": HOG_CONFIG}, out / f"{name}.joblib", compress=3)


if __name__ == "__main__":
    main(*sys.argv[1:3])
