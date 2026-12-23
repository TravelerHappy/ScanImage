"""วัดผลทุกโมเดลด้วยภาพชุดเดียวกัน ผ่าน predict.py ตัวเดียวกับที่เว็บใช้
ใช้: python evaluate.py <โฟลเดอร์ financial-documents> <โฟลเดอร์โมเดล> <โฟลเดอร์ผลลัพธ์>"""
import csv
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from sklearn.metrics import confusion_matrix, f1_score

from common import CLASSES, read_rows
from predict import MODELS, Classifier

SPLITS = ("val", "test", "test_unseen_layout")
FILES = {"vit": "vit.onnx", "svm_hog": "svm_hog.joblib", "rf_hog": "rf_hog.joblib"}
_loaded = {}


def answer(file, data, models):
    """คำตอบของทั้ง 3 โมเดลต่อภาพ 1 ภาพ"""
    cv2.setNumThreads(1)
    if not _loaded:
        _loaded.update({m: Classifier(models, m) for m in MODELS})
    image = Image.open(Path(data) / file).convert("RGB")
    return [_loaded[m].predict(image) for m in MODELS]


def main(data, models, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    result, wrong = {m: {} for m in MODELS}, []
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        for split in SPLITS:
            rows = read_rows(data, split)
            truth = [r["label"] for r in rows]
            answers = list(pool.map(partial(answer, data=data, models=models), [r["file"] for r in rows], chunksize=16))
            for m, pred in zip(MODELS, zip(*answers)):
                cm = confusion_matrix(truth, pred, labels=CLASSES)
                looks, ok = np.array([r["look"] for r in rows]), np.array(truth) == np.array(pred)
                result[m][split] = {
                    "accuracy": round(float(ok.mean()), 4),
                    "macro_f1": round(float(f1_score(truth, pred, labels=CLASSES, average="macro", zero_division=0)), 4),
                    "recall_per_class": {c: round(float(cm[i, i] / cm[i].sum()), 3) for i, c in enumerate(CLASSES)},
                    "accuracy_per_look": {k: round(float(ok[looks == k].mean()), 3) for k in ("screen", "scan", "photo")},
                    "confusion_matrix": cm.tolist()}
                wrong += [[m, split, r["file"], t, p] for r, t, p in zip(rows, truth, pred) if t != p]
                print(m, split, result[m][split]["accuracy"], flush=True)
    # จับเวลาแยกต่างหาก ทีละภาพและใช้ 1 คอร์ เวลาของแต่ละโมเดลจะได้เทียบกันได้
    cv2.setNumThreads(1)
    images = [Image.open(Path(data) / r["file"]).convert("RGB") for r in read_rows(data, "test")[::10]]
    for m in MODELS:
        clf, ms = Classifier(models, m), []
        clf.predict(images[0])
        for img in images:
            t = time.perf_counter()
            clf.predict(img)
            ms.append((time.perf_counter() - t) * 1000)
        result[m]["ms_per_image_median"] = round(float(np.median(ms)), 1)
        result[m]["file_mb"] = round((Path(models) / FILES[m]).stat().st_size / 1e6, 1)
        print(m, result[m]["ms_per_image_median"], "ms", result[m]["file_mb"], "MB")
    (out / "results.json").write_text(json.dumps({"classes": CLASSES, "models": result}, indent=1))
    with open(out / "wrong_answers.csv", "w", newline="") as fh:
        csv.writer(fh).writerows([["model", "split", "file", "truth", "predicted"], *wrong])


if __name__ == "__main__":
    main(*sys.argv[1:4])
