"""หาเกณฑ์เตือน "ไม่มั่นใจ" ของแต่ละโมเดล จากชุด val เท่านั้น แล้วบันทึกลง thresholds.json

เกณฑ์คือค่าที่ทำให้เว็บเตือน 20% ของภาพที่โมเดลมั่นใจน้อยที่สุด
ต้องหาแยกทีละโมเดล เพราะแต่ละตัวให้เปอร์เซ็นต์สูงต่ำไม่เหมือนกัน
ใช้: python web/set_thresholds.py dataset/financial-documents
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from predictor import MODELS_DIR, SUMMARIES, THRESHOLDS  # noqa: F401  เพิ่ม training/ ให้ import ได้
from common import CLASSES, read_rows
from predict import Classifier

WARN_SHARE = 0.20


def measure(name, data):
    rows = read_rows(data, "val")
    answers = np.array([CLASSES.index(r["label"]) for r in rows])
    classifier = Classifier(MODELS_DIR, name)
    p = np.array([classifier.predict_proba(Image.open(data / r["file"])) for r in rows])
    sure, right = p.max(1), p.argmax(1) == answers
    threshold = round(float(np.quantile(sure, WARN_SHARE)), 2)
    kept = sure >= threshold
    print(f"{name}: ถูกทั้งหมด {right.mean():.1%} | เกณฑ์ {threshold:.2f} | "
          f"เตือน {(~kept).mean():.1%} ของภาพ | ภาพที่ไม่เตือนถูก {right[kept].mean():.1%} | "
          f"ภาพที่เตือนถูก {right[~kept].mean():.1%}")
    return threshold


if __name__ == "__main__":
    names = list(SUMMARIES)
    with ProcessPoolExecutor(len(names)) as pool:  # วัดทั้ง 3 โมเดลพร้อมกัน
        values = pool.map(measure, names, [Path(sys.argv[1])] * len(names))
        result = dict(zip(names, values))
    THRESHOLDS.write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8")
