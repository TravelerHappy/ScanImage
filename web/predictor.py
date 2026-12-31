"""โหลดโมเดลทั้ง 3 ตัว และให้เว็บเรียกใช้แบบเดียวกันหมด

ทุกโมเดลมี prepare(รูป RGB) และ answer(ผลของ prepare) ที่คืนความน่าจะเป็น 11 ค่า เรียงตาม CLASSES
ค่าสุดท้ายคือ "เอกสารอื่น" ซึ่งไม่ใช่ประเภทที่ให้ผู้ใช้เห็น เว็บจะบอกว่าไม่รู้จักแทน
prepare เหมือนกันทุกโมเดล จึงทำครั้งเดียวแล้วให้ทุกโมเดลตอบต่อได้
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
OTHER = len(CLASSES)  # ตำแหน่งของคำตอบ "เอกสารอื่น"
INVOICE = [c["id"] for c in CLASSES].index("invoice")
BILLS = {"power": {"th": "บิลค่าไฟฟ้า", "en": "electricity bill"}, "water": {"th": "บิลค่าน้ำประปา", "en": "water bill"}}  # เพิ่มต่อท้ายคำว่าใบแจ้งหนี้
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


def ask_all(models, image):
    """ให้ทุกโมเดลที่พร้อมใช้ดูรูปเดียวกัน คืน {ชื่อโมเดล: (คำตอบ, ระดับความแน่ใจ, ชนิดของบิล)} ชนิดของบิลเป็น None ถ้าไม่ใช่บิลค่าน้ำหรือค่าไฟ"""
    ready = {name: m for name, m in models.items() if m.ready}
    first = next(iter(ready.values())).classifier
    prepared = first.prepare(image)
    answers = {name: m.classifier.answer(*prepared) for name, m in ready.items()}
    invoice = {name for name, a in answers.items() if max(range(len(a)), key=lambda i: a[i]) == INVOICE}
    bill = BILLS.get(first.kind(*prepared)) if invoice else None  # ทุกโมเดลใช้ตัวบอกชนิดบิลตัวเดียวกัน
    return {name: (answers[name], level(answers, name, m.threshold), bill if name in invoice else None) for name, m in ready.items()}


# SVM และ Random Forest ใช้ HOG เหมือนกันจึงมักผิดตามกัน การที่สองตัวนี้เห็นตรงกันจึงเป็นหลักฐานที่อ่อน
# ถ้า ViT ตอบต่างออกไปและมั่นใจตั้งแต่ค่านี้ขึ้นไป จะไม่นับว่ามีโมเดลอื่นยืนยันคำตอบ (เลือกค่าจากชุด val)
SURE_VIT = 0.70


def level(answers, chosen, threshold):
    """answers คือ {ชื่อโมเดล: ความน่าจะเป็น}
    clear ทุกโมเดลตอบตรงกัน, unsure เห็นด้วยแค่บางตัว
    unknown ตอบว่าเป็นเอกสารอื่น ไม่มีตัวไหนยืนยัน หรือมั่นใจต่ำกว่าเกณฑ์
    ViT แม่นกว่าอีกสองตัวมาก จึงดูแค่ความมั่นใจของตัวเอง ถ้ารอให้อีกสองตัวยืนยันด้วย จะเตือนทั้งที่ตอบถูกบ่อยเกินไป"""
    tops = {name: max(range(len(a)), key=lambda i: a[i]) for name, a in answers.items()}
    top, others = tops[chosen], [name for name in answers if name != chosen]
    agree = [name for name in others if tops[name] == top]
    if top == OTHER or answers[chosen][top] < threshold or (chosen != "vit" and others and not agree):
        return "unknown"
    if len(agree) == len(others):
        return "clear"
    if "vit" in others and "vit" not in agree and max(answers["vit"]) >= SURE_VIT:
        return "unknown"
    return "unsure"


def why_unknown(answers, chosen, threshold):
    """เหตุผลที่บอกว่าไม่รู้จัก ให้หน้าเว็บเลือกคำพูดให้ตรง
    other โมเดลมองว่าเป็นเอกสารอื่น, low มั่นใจต่ำกว่าเกณฑ์, alone ไม่มีโมเดลอื่นตอบตรงกัน"""
    top = max(range(len(answers[chosen])), key=lambda i: answers[chosen][i])
    return "other" if top == OTHER else "low" if answers[chosen][top] < threshold else "alone"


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
