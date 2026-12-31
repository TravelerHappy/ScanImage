"""หาเกณฑ์ความมั่นใจของแต่ละโมเดล จากชุด val เท่านั้น แล้วบันทึกลง thresholds.json

ViT: เว็บบอกว่า "ไม่รู้จัก" เมื่อมั่นใจต่ำกว่าเกณฑ์ เกณฑ์คือค่าต่ำสุดที่ทำให้คำตอบผิดซึ่งไม่ขึ้นว่า "ไม่รู้จัก" เหลือไม่เกิน 3% ของภาพใน 10 ประเภท
SVM และ Random Forest: เว็บบอกว่า "ไม่รู้จัก" เมื่อไม่มีโมเดลอื่นยืนยันคำตอบ (ดูกฎใน level ของ predictor.py) หรือเมื่อมั่นใจต่ำกว่าเกณฑ์
เกณฑ์คือค่าสูงสุดที่ทำให้ "ไม่รู้จัก" ขึ้นเพิ่มจากกรณีแรกไม่เกิน 1% ของภาพใน 10 ประเภท เพราะถ้าเตือนบ่อยเกินไป ผู้ใช้จะไม่เชื่อเว็บ
ภาพเอกสารอื่นใช้ดูอย่างเดียวว่าเว็บบอกว่าไม่รู้จักได้กี่ภาพ ไม่ได้ใช้เลือกเกณฑ์
ใช้: python web/set_thresholds.py dataset/financial-documents
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from predictor import MODELS_DIR, OTHER, SUMMARIES, THRESHOLDS, level  # noqa: F401  เพิ่ม training/ ให้ import ได้
from common import CLASSES, read_rows
from predict import Classifier

MOST_ADDED = 0.01  # SVM และ Random Forest
MOST_SILENT = 0.03  # ViT
NAMES = list(SUMMARIES)
classifiers = {}


def look(path):
    if not classifiers:
        classifiers.update({name: Classifier(MODELS_DIR, name) for name in NAMES})
    prepared = classifiers[NAMES[0]].prepare(Image.open(path))
    return [classifiers[name].answer(*prepared) for name in NAMES]


def levels(answers, name, threshold):
    return np.array([level(dict(zip(NAMES, a)), name, threshold) for a in answers])


def choose(answers, name, right):
    if name == "vit":
        wrong = answers[:, NAMES.index(name)].argmax(1) != right
        for threshold in np.arange(0.10, 1.0, 0.01):
            if np.mean(wrong & (levels(answers, name, threshold) != "unknown")) <= MOST_SILENT:
                break
        return round(float(threshold), 2)

    def shown(threshold):
        return np.mean(levels(answers, name, threshold) == "unknown")

    alone, best = shown(0), 0.0
    for threshold in np.arange(0.10, 1.0, 0.01):
        if shown(threshold) - alone > MOST_ADDED:
            break
        best = round(float(threshold), 2)
    return best


if __name__ == "__main__":
    data = Path(sys.argv[1])
    rows = read_rows(data, "val")
    right = np.array([CLASSES.index(r["label"]) for r in rows])
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        answers = np.array(list(pool.map(look, [data / r["file"] for r in rows], chunksize=10)))
    outside = answers[right == OTHER]
    answers, right = answers[right != OTHER], right[right != OTHER]
    result = {}
    for i, name in enumerate(NAMES):
        result[name] = choose(answers, name, right)
        got = levels(answers, name, result[name])
        ok = answers[:, i].argmax(1) == right
        print(f"{name}: ถูกทั้งหมด {ok.mean():.1%} | เกณฑ์ {result[name]:.2f}")
        for x in ("clear", "unsure", "unknown"):
            m = got == x
            print(f"  {x}: {m.mean():.1%} ของภาพ | ถูก {ok[m].mean():.1%} | ผิดคิดเป็น {(m & ~ok).mean():.1%} ของทั้งหมด")
        if len(outside):
            print(f"  เอกสารอื่นที่ขึ้นว่าไม่รู้จัก: {(levels(outside, name, result[name]) == 'unknown').mean():.1%} จาก {len(outside)} ภาพ")
    THRESHOLDS.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
