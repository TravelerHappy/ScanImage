"""ทายประเภทเอกสารจากภาพ 1 ภาพ เว็บเรียกใช้ไฟล์นี้ได้เลย ไม่ต้องมี PyTorch และไม่เขียนภาพลงดิสก์
ใช้: python predict.py <โฟลเดอร์โมเดล> <ไฟล์ภาพ>
โหลดเฉพาะไฟล์ .joblib ที่เราเทรนเอง เพราะไฟล์จากคนอื่นอาจซ่อนโค้ดอันตรายได้"""
import sys
from pathlib import Path

import cv2
import numpy as np

from common import CLASSES, letterbox
from hog_features import hog_one
from paper import straighten

MODELS = ("vit", "svm_hog", "rf_hog")
VIT_SIZE = 224
STORED_SIZE = 512  # ภาพในชุดเทรนถูกย่อด้านยาวเหลือ 512 พิกเซลก่อนเสมอ


def prepare(pil_image):
    """รับภาพ PIL (หมุนตาม EXIF มาแล้ว) คืนภาพ BGR ที่ย่อแบบเดียวกับชุดเทรน"""
    img = cv2.cvtColor(np.asarray(pil_image.convert("RGB")), cv2.COLOR_RGB2BGR)
    k = STORED_SIZE / max(img.shape[:2])
    if k < 1:
        h, w = img.shape[:2]
        img = cv2.resize(img, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)
    return img


class Classifier:
    def __init__(self, folder, name):
        self.name = name
        if name == "vit":
            import onnxruntime
            opts = onnxruntime.SessionOptions()
            opts.intra_op_num_threads = 1
            self.model = onnxruntime.InferenceSession(str(Path(folder) / "vit.onnx"), opts, providers=["CPUExecutionProvider"])
        elif name in MODELS:
            import joblib
            c = joblib.load(Path(folder) / f"{name}.joblib")
            self.model, self.hog = c["model"], c["hog"]
        else:
            raise ValueError(f"ไม่รู้จักโมเดล {name}")

    def vit(self, img):
        x = letterbox(img, VIT_SIZE).transpose(2, 0, 1)[None].astype(np.float32) / 127.5 - 1
        z = self.model.run(None, {"image": x})[0][0]
        e = np.exp(z - z.max())
        return e / e.sum()

    def predict_proba(self, pil_image):
        """คืนค่าความน่าจะเป็น 10 ตัว เรียงตาม CLASSES"""
        img = prepare(pil_image)
        paper = straighten(img)  # ตัดพื้นหลังออกถ้าหากระดาษเจอ
        if self.name == "vit":
            views = [paper] if paper is img else [img, paper]
            return np.mean([self.vit(v) for v in views], axis=0)
        return self.model.predict_proba(hog_one(paper, **self.hog)[None])[0]

    def predict(self, pil_image):
        return CLASSES[int(np.argmax(self.predict_proba(pil_image)))]


if __name__ == "__main__":
    from PIL import Image, ImageOps
    image = ImageOps.exif_transpose(Image.open(sys.argv[2]))
    for name in MODELS:
        p = Classifier(sys.argv[1], name).predict_proba(image)
        print(name, CLASSES[int(p.argmax())], f"{p.max():.2f}")
