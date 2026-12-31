"""ทายประเภทเอกสารจากภาพ 1 ภาพ เว็บเรียกใช้ไฟล์นี้ได้เลย ไม่ต้องมี PyTorch หรือ scikit-learn และไม่เขียนภาพลงดิสก์
ใช้: python predict.py <โฟลเดอร์โมเดล> <ไฟล์ภาพ>"""
import sys
from functools import cached_property, lru_cache
from pathlib import Path

import cv2
import numpy as np

import compact
from common import CLASSES
from hog_features import LINE_CELL, features, hog, join, title_scores, word_scores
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


def session(folder, file):
    import onnxruntime
    opts = onnxruntime.SessionOptions()
    opts.intra_op_num_threads = 1
    return onnxruntime.InferenceSession(str(Path(folder) / file), opts, providers=["CPUExecutionProvider"])


@lru_cache(1)
def shared(folder):
    """ส่วนที่ทุกโมเดลใช้ร่วมกัน โหลดครั้งเดียว: ตัวหากระดาษ ตัวหมุนภาพ และตัวบอกชนิดบิล"""
    return Paper(folder), Upright(folder), session(folder, "bill.onnx")


class View:
    """ภาพหนึ่งแบบที่เตรียมแล้ว SVM กับ Random Forest ใช้ HOG ชุดเดียวกัน จึงคำนวณครั้งแรกครั้งเดียว"""
    def __init__(self, full, paper, lines):
        self.both = [paper] if paper is full else [full, paper]  # ภาพเต็มกับภาพเฉพาะกระดาษ
        self.lines, self.pages = lines, {}

    @cached_property
    def read(self):
        return hog(self.lines, LINE_CELL)[None]

    def page_hogs(self, size, cell):
        if (size, cell) not in self.pages:
            self.pages[size, cell] = np.stack([features(v, size, cell) for v in self.both])
        return self.pages[size, cell]


class Classifier:
    def __init__(self, folder, name):
        self.name = name
        self.finder, self.upright, self.bill = shared(str(folder))
        if name == "vit":
            self.model = session(folder, "vit.onnx")
        elif name in MODELS:
            self.model, self.reader, self.words, self.hog, self.scale = compact.load(Path(folder) / f"{name}.npz")
        else:
            raise ValueError(f"ไม่รู้จักโมเดล {name}")

    def vit(self, img, lines):
        x = page(img).transpose(2, 0, 1)[None].astype(np.float32) / 127.5 - 1
        z = self.model.run(None, {"page": x, "lines": lines})[0][0]
        e = np.exp(z - z.max())
        return e / e.sum()

    def prepare(self, pil_image):
        """ขยายกระดาษที่ถ่ายจากไกล ทำภาพ 4 แบบ แล้วหากระดาษ หมุนให้ตั้งตรง และตัดบรรทัดตัวหนังสือของแต่ละแบบ ใช้เหมือนกันทุกโมเดล"""
        return [View(*clean(v, self.finder, self.upright)) for v in views(to_bgr(pil_image), self.finder)]

    def answer(self, *prepared):
        """เฉลี่ยคำตอบจากทุกแบบของภาพ"""
        return settle(np.mean([self.raw(v) for v in prepared], axis=0), SURE_OTHER[self.name])

    def kind(self, *prepared):
        """บิลนี้เป็นค่าอะไร คืนค่าจาก KINDS ใช้เมื่อคำตอบคือใบแจ้งหนี้เท่านั้น ทุกโมเดลได้คำตอบเดียวกัน"""
        p = np.mean([self.kind_chance(v.lines) for v in prepared], axis=0)
        return KINDS[int(p.argmax())] if p.max() >= SURE_KIND else ""

    def kind_chance(self, lines):
        z = self.bill.run(None, {"lines": lines[None].astype(np.float32) / 255})[0][0]
        e = np.exp(z - z.max())
        return e / e.sum()

    def raw(self, view):
        """คำตอบจากภาพแบบเดียว ก่อนตัดสินว่าเป็นเอกสารอื่นหรือไม่ เฉลี่ยจากภาพเต็มกับภาพเฉพาะกระดาษ"""
        if self.name == "vit":
            x = view.lines[None].astype(np.float32) / 255
            return np.mean([self.vit(v, x) for v in view.both], axis=0)
        empty = view.lines.max((1, 2))[None] == 0
        text = np.hstack([title_scores(self.reader, view.read, empty), word_scores(self.words, view.read, empty)])
        return self.model.predict_proba(join(view.page_hogs(**self.hog), np.repeat(text, len(view.both), 0), self.scale)).mean(0)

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
