"""ทายประเภทเอกสารจากภาพ 1 ภาพ เว็บเรียกใช้ไฟล์นี้ได้เลย ไม่ต้องมี PyTorch และไม่เขียนภาพลงดิสก์
ใช้: python predict.py <โฟลเดอร์โมเดล> <ไฟล์ภาพ>
โหลดเฉพาะไฟล์ .joblib ที่เราเทรนเอง เพราะไฟล์จากคนอื่นอาจซ่อนโค้ดอันตรายได้"""
import sys
from pathlib import Path

import cv2
import numpy as np

from common import CLASSES
from hog_features import features, join, line_hog, quick, title_scores, word_scores
from orient import Upright
from paper import Paper
from pipeline import PAGE_SIZE, STORED_SIZE, clean, page, views  # noqa: F401

MODELS = ("vit", "svm_hog", "rf_hog")
# ตอบว่า "เอกสารอื่น" เฉพาะเมื่อมั่นใจตั้งแต่ค่านี้ขึ้นไป ไม่อย่างนั้นเอกสารใน 10 ประเภทจะถูกปฏิเสธโดยไม่จำเป็น (เลือกค่าจากชุด val)
SURE_OTHER = {"vit": 0.0, "svm_hog": 0.36, "rf_hog": 0.0}
KINDS = ("", "power", "water")  # บิลค่าอะไร ว่างคือไม่ใช่ค่าไฟฟ้าหรือค่าน้ำประปา
SURE_KIND = .5  # มั่นใจต่ำกว่านี้จะไม่บอกชนิดบิล (เลือกค่าจากชุด val)


def to_bgr(pil_image):
    """รับภาพ PIL (หมุนตาม EXIF มาแล้ว)"""
    return cv2.cvtColor(np.asarray(pil_image.convert("RGB")), cv2.COLOR_RGB2BGR)


def settle(p, sure):
    """ถ้าความน่าจะเป็นของ "เอกสารอื่น" ต่ำกว่า sure ให้เลือกจาก 10 ประเภทเท่านั้น"""
    if p[-1] >= sure:
        return p
    p = np.append(p[:-1], 0)
    return p / p.sum()


class Classifier:
    def __init__(self, folder, name):
        self.name = name
        self.finder, self.upright = Paper(folder), Upright(folder)
        import onnxruntime
        opts = onnxruntime.SessionOptions()
        opts.intra_op_num_threads = 1
        self.bill = onnxruntime.InferenceSession(str(Path(folder) / "bill.onnx"), opts, providers=["CPUExecutionProvider"])  # ใช้ร่วมกันทุกโมเดล
        if name == "vit":
            self.model = onnxruntime.InferenceSession(str(Path(folder) / "vit.onnx"), opts, providers=["CPUExecutionProvider"])
        elif name in MODELS:
            import joblib
            c = joblib.load(Path(folder) / f"{name}.joblib")
            self.model, self.reader, self.words, self.hog, self.scale = c["model"], c["reader"], c["words"], c["hog"], c["title_scale"]
            if name == "svm_hog":
                quick([self.model, self.reader, *self.words])
        else:
            raise ValueError(f"ไม่รู้จักโมเดล {name}")

    def vit(self, img, lines):
        x = page(img).transpose(2, 0, 1)[None].astype(np.float32) / 127.5 - 1
        z = self.model.run(None, {"page": x, "lines": lines})[0][0]
        e = np.exp(z - z.max())
        return e / e.sum()

    def prepare(self, pil_image):
        """ขยายกระดาษที่ถ่ายจากไกล ทำภาพ 4 แบบ แล้วหากระดาษ หมุนให้ตั้งตรง และตัดบรรทัดตัวหนังสือของแต่ละแบบ ใช้เหมือนกันทุกโมเดล"""
        return [clean(v, self.finder, self.upright) for v in views(to_bgr(pil_image), self.finder)]

    def answer(self, *prepared):
        """เฉลี่ยคำตอบจากทุกแบบของภาพ"""
        return settle(np.mean([self.raw(*v) for v in prepared], axis=0), SURE_OTHER[self.name])

    def kind(self, *prepared):
        """บิลนี้เป็นค่าอะไร คืนค่าจาก KINDS ใช้เมื่อคำตอบคือใบแจ้งหนี้เท่านั้น ทุกโมเดลได้คำตอบเดียวกัน"""
        p = np.mean([self.kind_chance(lines) for _, _, lines in prepared], axis=0)
        return KINDS[int(p.argmax())] if p.max() >= SURE_KIND else ""

    def kind_chance(self, lines):
        z = self.bill.run(None, {"lines": lines[None].astype(np.float32) / 255})[0][0]
        e = np.exp(z - z.max())
        return e / e.sum()

    def raw(self, full, paper, lines):
        """คำตอบจากภาพแบบเดียว ก่อนตัดสินว่าเป็นเอกสารอื่นหรือไม่"""
        both = [paper] if paper is full else [full, paper]  # เฉลี่ยคำตอบจากภาพเต็มกับภาพเฉพาะกระดาษ
        if self.name == "vit":
            x = lines[None].astype(np.float32) / 255
            return np.mean([self.vit(v, x) for v in both], axis=0)
        read, empty = np.stack([line_hog(v) for v in lines])[None], lines.max((1, 2))[None] == 0
        text = np.hstack([title_scores(self.reader, read, empty), word_scores(self.words, read, empty)])
        hogs = np.stack([features(v, **self.hog) for v in both])
        return self.model.predict_proba(join(hogs, np.repeat(text, len(both), 0), self.scale)).mean(0)

    def predict_proba(self, pil_image):
        """คืนค่าความน่าจะเป็น 11 ตัว เรียงตาม CLASSES ตัวสุดท้ายคือเอกสารอื่น"""
        return self.answer(*self.prepare(pil_image))

    def predict(self, pil_image):
        return CLASSES[int(np.argmax(self.predict_proba(pil_image)))]


if __name__ == "__main__":
    from PIL import Image, ImageOps
    image = ImageOps.exif_transpose(Image.open(sys.argv[2]))
    for name in MODELS:
        c = Classifier(sys.argv[1], name)
        ready = c.prepare(image)
        p = c.answer(*ready)
        print(name, CLASSES[int(p.argmax())], f"{p.max():.2f}", c.kind(*ready))
