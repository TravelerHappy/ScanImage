"""หมุนภาพตะแคงหรือกลับหัวให้ตั้งตรง โดยดูว่าตัวหนังสือหันทางไหน

ลองหมุนภาพครบ 4 ทิศ ตัดบรรทัดตัวหนังสือจากแต่ละทิศ แล้วให้ตัวอ่านขนาดเล็ก (transformer แบบเดียวกับ reader.py ไม่ใช่ CNN)
บอกว่าแต่ละบรรทัดตั้งตรง กลับหัว หรือตะแคง ถ้าไม่มั่นใจพอจะไม่หมุน"""
from pathlib import Path

import numpy as np

from lines import text_lines

UPRIGHT, FLIPPED, SIDEWAYS = 0, 1, 2
SEEN = np.array([UPRIGHT, SIDEWAYS, FLIPPED, SIDEWAYS])  # ภาพตั้งตรงที่ถูกหมุนไปอีก 0, 90, 180, 270 องศาจะดูเป็นแบบไหน
SURE = 3.  # คะแนนต้องสูงกว่าการไม่หมุนอย่างน้อยเท่านี้จึงจะหมุน เลือกจากชุด val ให้ภาพที่ตั้งตรงอยู่แล้วแทบไม่ถูกหมุน


def turn(img, k):
    """หมุนทวนเข็มนาฬิกา k x 90 องศา"""
    return np.ascontiguousarray(np.rot90(img, k)) if k % 4 else img


def scores(logp, found):
    """logp: (ภาพ, 4 ทิศ, บรรทัด, 3) คืนคะแนน (ภาพ, 4) ว่าต้องหมุนภาพกี่ครั้งจึงตั้งตรง บรรทัดเดียวมีผลได้ไม่เกิน 4 คะแนน"""
    s = np.maximum(logp, -4) * found[..., None]
    return np.stack([sum(s[:, a, :, SEEN[(a - k) % 4]].sum(1) for a in range(4)) for k in range(4)], 1)


def decide(s):
    return np.where(s.max(1) - s[:, 0] > SURE, s.argmax(1), 0)


class Upright:
    def __init__(self, folder):
        import onnxruntime
        opts = onnxruntime.SessionOptions()
        opts.intra_op_num_threads = 1
        self.model = onnxruntime.InferenceSession(str(Path(folder) / "orient.onnx"), opts, providers=["CPUExecutionProvider"])

    def turns(self, paper):
        """คืน (ต้องหมุนกี่ครั้ง, บรรทัดตัวหนังสือของภาพหลังหมุน)"""
        lines = np.stack([text_lines(turn(paper, a)) for a in range(4)])
        z = self.model.run(None, {"lines": lines.reshape(-1, *lines.shape[2:]).astype(np.float32) / 255})[0]
        z = z - z.max(1, keepdims=True)
        logp = z - np.log(np.exp(z).sum(1, keepdims=True))
        k = int(decide(scores(logp.reshape(1, 4, -1, 3), lines.max((2, 3))[None] > 0))[0])
        return k, lines[k]
