"""โหลดโมเดลทั้ง 3 ตัว และให้เว็บเรียกใช้แบบเดียวกันหมด

ทุกโมเดลมี predict(รูป RGB) ที่คืนความน่าจะเป็น 10 ค่า เรียงตาม CLASSES
โมเดลที่ยังไม่มีไฟล์จะมี ready เป็น False และเว็บจะไม่ให้เลือก
"""
import logging
from pathlib import Path

MODELS_DIR = Path(__file__).parent.parent / "models"

CLASSES = [
    {"id": "transfer_slip", "th": "สลิปโอนเงิน", "en": "Transfer slip"},
    {"id": "receipt", "th": "ใบเสร็จรับเงิน", "en": "Receipt"},
    {"id": "invoice", "th": "ใบแจ้งหนี้", "en": "Invoice"},
    {"id": "tax_invoice", "th": "ใบกำกับภาษี", "en": "Tax invoice"},
    {"id": "passbook", "th": "หน้าสมุดบัญชีธนาคาร", "en": "Passbook page"},
    {"id": "cheque", "th": "เช็ค", "en": "Cheque"},
    {"id": "bank_statement", "th": "รายการเดินบัญชี", "en": "Bank statement"},
    {"id": "credit_card_statement", "th": "ใบแจ้งยอดบัตรเครดิต", "en": "Credit card statement"},
    {"id": "payslip", "th": "สลิปเงินเดือน", "en": "Payslip"},
    {"id": "withholding_tax", "th": "หนังสือรับรองหักภาษี ณ ที่จ่าย (50 ทวิ)", "en": "Withholding tax certificate"},
]

log = logging.getLogger("scanimage")


class Model:
    def __init__(self, id, name, summary, load, threshold=0.6, accuracy=None):
        self.id, self.name, self.summary = id, name, summary
        self.threshold = threshold  # มั่นใจต่ำกว่านี้ เว็บจะเตือนให้ตรวจด้วยตา
        self.accuracy = accuracy
        try:
            self.predict = load()
            self.ready = True
        except FileNotFoundError:
            self.predict = None
            self.ready = False
            log.warning("ยังไม่มีไฟล์ของโมเดล %s", id)


def _waiting_for_file(name):
    def load():
        raise FileNotFoundError(MODELS_DIR / name)
    return load


def load_models():
    models = [
        Model("vit", "ViT ขนาดเล็ก", "แบ่งรูปเป็นช่องเล็ก ๆ แล้วดูว่าแต่ละช่องสัมพันธ์กันอย่างไร",
              _waiting_for_file("vit")),
        Model("svm", "SVM + HOG", "สรุปทิศทางของเส้นในรูปเป็นตัวเลข แล้วหาเส้นแบ่งระหว่างประเภท",
              _waiting_for_file("svm")),
        Model("rf", "Random Forest + HOG", "ใช้ตัวเลขชุดเดียวกับ SVM แต่ให้ต้นไม้ตัดสินใจหลายต้นช่วยกันโหวต",
              _waiting_for_file("rf")),
    ]
    return {m.id: m for m in models}
