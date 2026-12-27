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


class Pages:
    """ภาพเล็กทั้งชุดในไฟล์เดียวแบบ JPEG อ่านทีละภาพด้วย pages[i] ใช้ที่ว่างประมาณ 1 ใน 10 ของภาพดิบ ชุดเทรนใหญ่เกินกว่าจะเก็บดิบได้"""
    def __init__(self, file):
        self.data, self.ends = np.load(f"{file}.npy", mmap_mode="r"), np.load(f"{file}_ends.npy")

    def __len__(self):
        return len(self.ends)

    def __getitem__(self, i):
        return cv2.imdecode(np.asarray(self.data[self.ends[i - 1] if i else 0:self.ends[i]]), cv2.IMREAD_COLOR)

    @staticmethod
    def pack(img):
        return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 95, cv2.IMWRITE_JPEG_SAMPLING_FACTOR, cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])[1].ravel()

    @staticmethod
    def save(file, packed):
        np.save(f"{file}.npy", np.concatenate(packed))
        np.save(f"{file}_ends.npy", np.cumsum([len(p) for p in packed]))


def read_rows(data, split):
    with open(Path(data) / "labels.csv", newline="") as fh:
        return [r for r in csv.DictReader(fh) if r["split"] == split]


def bill_kinds(data, rows):
    """แต่ละภาพเป็นบิลหรือใบเสร็จค่าอะไร: power, water หรือว่างถ้าไม่ใช่ทั้งสองอย่าง อ่านจาก kinds.csv"""
    with open(Path(data) / "kinds.csv", newline="") as fh:
        kinds = {r["file"]: r["kind"] for r in csv.DictReader(fh)}
    return [kinds.get(r["file"], "") for r in rows]
