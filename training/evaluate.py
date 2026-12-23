"""วัดผลทุกโมเดลด้วยภาพชุดเดียวกัน ทีละภาพเหมือนตอนใช้บนเว็บ
ใช้: python evaluate.py <โฟลเดอร์ financial-documents> <โฟลเดอร์โมเดล> <โฟลเดอร์ผลลัพธ์>"""
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
from sklearn.metrics import confusion_matrix, f1_score

from common import CLASSES, read_rows
from predict import MODELS, Classifier

SPLITS = ("val", "test", "test_unseen_layout")


def main(data, models, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    result, wrong = {}, []
    clfs = {m: Classifier(models, m) for m in MODELS}
    for split in SPLITS:
        rows = read_rows(data, split)
        truth = [r["label"] for r in rows]
        images = [Image.open(Path(data) / r["file"]).convert("RGB") for r in rows]
        for m, clf in clfs.items():
            clf.predict(images[0])  # อุ่นเครื่องก่อนจับเวลา
            pred, ms = [], []
            for img in images:
                t = time.perf_counter()
                pred.append(clf.predict(img))
                ms.append((time.perf_counter() - t) * 1000)
            cm = confusion_matrix(truth, pred, labels=CLASSES)
            looks = np.array([r["look"] for r in rows])
            ok = np.array(truth) == np.array(pred)
            result.setdefault(m, {})[split] = {
                "accuracy": round(float(ok.mean()), 4),
                "macro_f1": round(float(f1_score(truth, pred, labels=CLASSES, average="macro", zero_division=0)), 4),
                "ms_per_image_median": round(float(np.median(ms)), 1),
                "recall_per_class": {c: round(float(cm[i, i] / cm[i].sum()), 3) for i, c in enumerate(CLASSES)},
                "accuracy_per_look": {k: round(float(ok[looks == k].mean()), 3) for k in ("screen", "scan", "photo")},
                "confusion_matrix": cm.tolist()}
            wrong += [[m, split, r["file"], t, p] for r, t, p in zip(rows, truth, pred) if t != p]
            print(m, split, result[m][split]["accuracy"], result[m][split]["ms_per_image_median"], "ms", flush=True)
    for m in MODELS:
        files = Path(models).glob("vit.onnx" if m == "vit" else f"{m}.joblib")
        result[m]["file_mb"] = round(sum(f.stat().st_size for f in files) / 1e6, 1)
    (out / "results.json").write_text(json.dumps({"classes": CLASSES, "models": result}, indent=1))
    with open(out / "wrong_answers.csv", "w", newline="") as fh:
        csv.writer(fh).writerows([["model", "split", "file", "truth", "predicted"], *wrong])


if __name__ == "__main__":
    main(*sys.argv[1:4])
