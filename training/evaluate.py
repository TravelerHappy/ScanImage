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

from common import CLASSES, bill_kinds, read_rows
from orient import turn
from predict import KINDS, MODELS, Classifier

# test_turned คือชุด test ที่ถูกหมุน 90, 180 หรือ 270 องศา ส่วน check คือหน้าตาใหม่ล้วนของรอบล่าสุด ซึ่งไม่เคยใช้เลือกค่าใด ๆ
SPLITS = ("train", "val", "test", "test_unseen_layout", "test_turned", "check")
FILES = {"vit": "vit.onnx", "svm_hog": "svm_hog.npz", "rf_hog": "rf_hog.npz"}
TRAIN_STEP = 24  # ชุด train วัดแค่ 1 ใน 24 (1,000 ภาพ) เพื่อดูว่าโมเดลท่องจำแค่ไหน
_loaded = {}


def answer(job, data, models):
    """ความน่าจะเป็นและชนิดบิลจากทุกโมเดลต่อภาพ 1 ภาพ"""
    file, k = job
    cv2.setNumThreads(1)
    if not _loaded:
        _loaded.update({m: Classifier(models, m) for m in MODELS})
    image = Image.open(Path(data) / file).convert("RGB")
    if k:
        image = Image.fromarray(turn(np.asarray(image), k))
    ready = _loaded[MODELS[0]].prepare(image)
    return np.stack([_loaded[m].answer(*ready) for m in MODELS]), [_loaded[m].kind(*ready) for m in MODELS]


def sheet_groups(data):
    file = Path(data) / "groups.csv"
    if not file.exists():
        return {}
    with open(file, newline="") as fh:
        return {r["file"]: r["group"] for r in csv.DictReader(fh)}


def groups(data, rows):
    """แบ่งภาพทดสอบตามรอบที่สร้าง ชนิดเอกสารใหม่ของรอบที่ 5 ระยะถ่าย บิลค่าน้ำค่าไฟ บิลร้าน ภาษา ลายน้ำหรือตราประทับ และการมองเห็นชื่อเอกสาร จาก info.csv ที่ describe.js และ visible.py สร้าง"""
    file = Path(data) / "info.csv"
    if not file.exists():
        return {}
    with open(file, newline="") as fh:
        info = {r["file"]: r for r in csv.DictReader(fh)}
    new, newest = (np.array([k in r["file"] for r in rows]) for k in ("r4_", "r5_"))
    label = np.array([r["label"] for r in rows])
    hidden = np.array([info.get(r["file"], {}).get("title") == "hidden" for r in rows])  # ชื่อเอกสารถูกตัดหรือบังจนอ่านไม่ได้
    thai, marked = (np.array([info.get(r["file"], {}).get(k) == v for r in rows]) for k, v in (("language", "thai"), ("marked", "1")))
    far_near = np.array([r["distance"] for r in rows])  # ระยะถ่ายของภาพรอบที่ 9 ถึง 11
    group = np.array([sheet_groups(data).get(r["file"], "") for r in rows])  # กลุ่มของภาพรอบที่ 10 และ 11
    ten, statement = label != "other", np.isin(label, ["bank_statement", "credit_card_statement"])
    return {"round3": ~new & ~newest, "round4": new, "ten_types": ten, "new_statements": newest & statement, "two_titles": newest & ten & ~statement,
            "near": far_near == "near", "far": far_near == "far", "usual_distance": np.array([any(k in r["file"] for k in ("r9_", "r10_", "r11_")) for r in rows]) & (far_near == ""),
            "utility_bills": np.array([k != "" for k in bill_kinds(data, rows)]) & (label == "invoice"), "utility_receipts": np.array([k != "" for k in bill_kinds(data, rows)]) & (label == "receipt"),
            "shop_unpaid": (group == "shop") & (label == "invoice"), "shop_paid": (group == "shop") & (label == "receipt"), "look_alike": group == "alike",
            "till_paid": (group == "till") & (label == "receipt"), "till_unpaid": (group == "till") & (label == "invoice"), "company_papers": group == "english", "stamped_paid": group == "stamped",
            "other": ~ten, "thai": thai & ten, "english": ~thai & ten, "marked": marked & ten,
            "title_seen": ten & ~hidden, "title_hidden": ten & hidden}


def main(data, models, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    result, wrong = {m: {} for m in MODELS}, []
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        for split in SPLITS:
            turned = split == "test_turned"
            rows = read_rows(data, "test" if turned else split)
            if split == "train":
                rows = rows[::TRAIN_STEP]
            if not rows:  # ชุดเล็กของ demo.py ไม่มีโฟลเดอร์ check
                continue
            truth = [r["label"] for r in rows]
            probs, told = zip(*pool.map(partial(answer, data=data, models=models), [(r["file"], 1 + i % 3 if turned else 0) for i, r in enumerate(rows)], chunksize=16))
            probs, told, kinds = np.stack(probs), np.array(told), np.array(bill_kinds(data, rows))
            np.save(out / f"probabilities_{split}.npy", probs.astype(np.float32))  # (ภาพ, โมเดล, ประเภท)
            for i, m in enumerate(MODELS):
                pred = [CLASSES[j] for j in probs[:, i].argmax(1)]
                cm = confusion_matrix(truth, pred, labels=CLASSES)
                looks, ok = np.array([r["look"] for r in rows]), np.array(truth) == np.array(pred)
                result[m][split] = {
                    "accuracy": round(float(ok.mean()), 4),
                    "macro_f1": round(float(f1_score(truth, pred, labels=CLASSES, average="macro", zero_division=0)), 4),
                    "recall_per_class": {c: round(float(cm[j, j] / cm[j].sum()), 3) for j, c in enumerate(CLASSES) if cm[j].any()},
                    "accuracy_per_look": {k: round(float(ok[looks == k].mean()), 3) for k in ("screen", "scan", "photo")},
                    "accuracy_per_group": {k: round(float(ok[v].mean()), 3) for k, v in ({} if split == "train" else groups(data, rows)).items() if v.any()},
                    "bill_kind": {k or "none": round(float((told[v, i] == k).mean()), 3) for k in KINDS if (v := (kinds == k) & (np.array(truth) == "invoice") & ok).any()},  # เฉพาะใบแจ้งหนี้ที่ตอบประเภทถูก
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
