"""โหลดโมเดลทั้ง 3 ตัว และให้เว็บเรียกใช้แบบเดียวกันหมด

ทุกโมเดลมี prepare(รูป RGB) และ answer(ผลของ prepare) ที่คืนความน่าจะเป็น 10 ค่า เรียงตาม CLASSES
prepare เหมือนกันทุกโมเดล จึงทำครั้งเดียวแล้วให้ทั้ง 3 โมเดลตอบต่อได้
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
        self.threshold = threshold  # มั่นใจต่ำกว่านี้ เว็บจะบอกว่าไม่รู้จักเอกสารนี้แน่ชัด
        self.accuracy = accuracy  # สัดส่วนที่ตอบถูกในชุด test หรือ None ถ้ายังไม่ได้วัด
        self.unseen_accuracy = unseen_accuracy  # เหมือนกัน แต่วัดกับหน้าตาเอกสารที่ไม่เคยเรียน
        self.classifier = None
        try:
            self.classifier = load()
        except Exception as problem:
            log.warning("โหลดโมเดล %s ไม่ได้: %s", id, problem)
        self.ready = self.classifier is not None


def ask_all(models, chosen, image):
    """ให้ทุกโมเดลที่พร้อมใช้ดูรูปเดียวกัน คืนคำตอบของโมเดลที่เลือก และระดับความแน่ใจ"""
    prepared = chosen.classifier.prepare(image)
    answer = chosen.classifier.answer(*prepared)
    others = [m.classifier.answer(*prepared) for m in models.values() if m.ready and m is not chosen]
    return answer, level(answer, others, chosen.threshold)


def level(answer, others, threshold):
    """clear ทุกโมเดลตอบตรงกัน, unsure เห็นด้วยแค่บางตัว, unknown ไม่มีตัวไหนเห็นด้วยหรือมั่นใจต่ำกว่าเกณฑ์"""
    top = max(range(len(answer)), key=lambda i: answer[i])
    agree = sum(max(range(len(o)), key=lambda i: o[i]) == top for o in others)
    if answer[top] < threshold or (len(others) > 0 and agree == 0):
        return "unknown"
    return "clear" if agree == len(others) else "unsure"


def _loader(name):
    def load():
        from predict import Classifier

        return Classifier(MODELS_DIR, name)
    return load


def load_models():
    thresholds = json.loads(THRESHOLDS.read_text(encoding="utf-8"))
    return {
        name: Model(name, INFO["models"][name]["name"], summary, _loader(name),
                    thresholds[name], INFO["models"][name]["test_accuracy"],
                    INFO["models"][name]["unseen_layout_accuracy"])
        for name, summary in SUMMARIES.items()
    }
