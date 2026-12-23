"""โหลดโมเดลทั้ง 3 ตัว และให้เว็บเรียกใช้แบบเดียวกันหมด

ทุกโมเดลมี predict(รูป RGB) ที่คืนความน่าจะเป็น 10 ค่า เรียงตาม CLASSES
โมเดลที่โหลดไม่ได้จะมี ready เป็น False และเว็บจะไม่ให้เลือก
"""
import json
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
MODELS_DIR = ROOT / "models"
THRESHOLDS = Path(__file__).parent / "thresholds.json"

# ใช้โค้ดเตรียมรูปชุดเดียวกับตอนเทรน ถ้าเตรียมไม่เหมือนกัน โมเดลจะตอบผิด
sys.path.insert(0, str(ROOT / "training"))

SUMMARIES = {
    "vit": "แบ่งรูปเป็นช่องเล็ก ๆ แล้วดูว่าแต่ละช่องสัมพันธ์กันอย่างไร",
    "svm_hog": "สรุปทิศทางของเส้นในรูปเป็นตัวเลข แล้วหาเส้นแบ่งระหว่างประเภท",
    "rf_hog": "ใช้ตัวเลขจาก HOG เหมือน SVM แต่ให้ต้นไม้ตัดสินใจหลายต้นช่วยกันโหวต",
}

INFO = json.loads((MODELS_DIR / "models.json").read_text(encoding="utf-8"))
CLASSES = INFO["classes"]
log = logging.getLogger("scanimage")


class Model:
    def __init__(self, id, name, summary, load, threshold=0.0, accuracy=None, unseen_accuracy=None):
        self.id, self.name, self.summary = id, name, summary
        self.threshold = threshold  # มั่นใจต่ำกว่านี้ เว็บจะเตือนให้ตรวจด้วยตา
        self.accuracy = accuracy  # สัดส่วนที่ตอบถูกในชุด test หรือ None ถ้ายังไม่ได้วัด
        self.unseen_accuracy = unseen_accuracy  # เหมือนกัน แต่วัดกับหน้าตาเอกสารที่ไม่เคยเรียน
        self.predict = None
        try:
            self.predict = load()
        except Exception as problem:
            log.warning("โหลดโมเดล %s ไม่ได้: %s", id, problem)
        self.ready = self.predict is not None


def _loader(name):
    def load():
        from predict import Classifier

        return Classifier(MODELS_DIR, name).predict_proba
    return load


def load_models():
    thresholds = json.loads(THRESHOLDS.read_text(encoding="utf-8"))
    return {
        name: Model(name, INFO["models"][name]["name"], summary, _loader(name),
                    thresholds[name], INFO["models"][name]["test_accuracy"],
                    INFO["models"][name]["unseen_layout_accuracy"])
        for name, summary in SUMMARIES.items()
    }
