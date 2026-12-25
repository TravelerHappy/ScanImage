"""ส่วนที่ทุกโมเดลใช้ร่วมกัน: รายชื่อประเภท การอ่านภาพ และการย่อภาพ"""
import csv
from pathlib import Path

import cv2
import numpy as np

CLASSES = ["transfer_slip", "receipt", "invoice", "tax_invoice", "passbook",
           "cheque", "bank_statement", "credit_card_statement", "payslip", "withholding_tax",
           "other"]  # "other" คือเอกสารนอก 10 ประเภท หรือภาพที่ไม่ใช่เอกสาร เว็บจะตอบว่าไม่รู้จัก


def letterbox(img, size):
    """ย่อภาพให้พอดีกรอบสี่เหลี่ยมจัตุรัสโดยไม่บิดสัดส่วน ส่วนที่เหลือเติมด้วยสีเฉลี่ยของภาพ"""
    h, w = img.shape[:2]
    k = size / max(h, w)
    nh, nw = max(1, round(h * k)), max(1, round(w * k))
    small = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
    out = np.empty((size, size, 3), np.uint8)
    out[:] = small.reshape(-1, 3).mean(0).astype(np.uint8)
    y, x = (size - nh) // 2, (size - nw) // 2
    out[y:y + nh, x:x + nw] = small
    return out


def read_rows(data, split):
    with open(Path(data) / "labels.csv", newline="") as fh:
        return [r for r in csv.DictReader(fh) if r["split"] == split]
