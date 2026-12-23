"""เทรน SVM + HOG และ Random Forest + HOG
ใช้: python train_classic.py <โฟลเดอร์ financial-documents> <โฟลเดอร์เก็บโมเดล>"""
import sys
import time
from pathlib import Path

import joblib
from sklearn.calibration import CalibratedClassifierCV
from sklearn.decomposition import PCA
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline
from sklearn.svm import SVC

from common import load_split
from hog_features import HOG_CONFIG, hog_many


def main(data, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    feats = {}
    for split in ("train", "val"):
        images, y, _ = load_split(data, split, HOG_CONFIG["size"])
        feats[split] = hog_many(images, **HOG_CONFIG), y
    models = {
        # PCA ย่อตัวเลข HOG 1,764 ตัวเหลือ 300 ตัว ทำให้ SVM เร็วขึ้น
        # SVM ไม่มีค่าความมั่นใจในตัว จึงใช้ temperature scaling แปลงคะแนนเป็นความน่าจะเป็น (คำนวณจากชุด train เท่านั้น)
        "svm_hog": CalibratedClassifierCV(
            make_pipeline(PCA(300, svd_solver="randomized", random_state=0), SVC(C=10, gamma="scale", break_ties=True)),
            method="temperature", cv=5, ensemble=False),
        "rf_hog": RandomForestClassifier(500, max_features="sqrt", n_jobs=-1, random_state=0),
    }
    for name, model in models.items():
        t = time.time()
        model.fit(*feats["train"])
        print(f"{name}: train {time.time() - t:.1f}s  val accuracy {model.score(*feats['val']):.3f}", flush=True)
        if name == "rf_hog":
            model.n_jobs = 1  # ตอบทีละภาพใช้คอร์เดียวเร็วกว่า
        joblib.dump({"model": model, "hog": HOG_CONFIG}, out / f"{name}.joblib", compress=3)


if __name__ == "__main__":
    main(*sys.argv[1:3])
