"""HOG: สรุปทิศทางของเส้นและขอบในแต่ละช่องของภาพเป็นตัวเลข (คำนวณด้วยสูตรตายตัว ไม่ได้เรียนรู้ และไม่ใช่ CNN)"""
import cv2
import numpy as np

from common import letterbox

HOG_CONFIG = dict(size=256, cell=32)  # เลือกจากคะแนนชุด val และการกันหน้าตาไว้ 1 แบบจากชุด train
LINE_CELL = 8  # ขนาดช่องของ HOG ในบรรทัดตัวหนังสือ
TITLE_SCALE = 2.5  # น้ำหนักของคะแนนจากตัวหนังสือเทียบกับ HOG มีผลกับ SVM เท่านั้น


def hog(images, cell, root=False):
    """HOG ของภาพขาวดำขนาดเท่ากันหลายภาพพร้อมกัน (จำนวน, สูง, กว้าง) ได้ค่าเท่ากับ hog ของ scikit-image แต่ใช้แค่ numpy และเร็วกว่า
    1. แต่ละจุดเปลี่ยนความสว่างไปทางไหนและแรงแค่ไหน 2. แต่ละช่องขนาด cell รวมแรงแยกตาม 9 ทิศ
    3. ปรับความเข้มทีละกลุ่ม 2 x 2 ช่อง (L2-Hys) แสงที่ต่างกันจึงมีผลน้อยลง"""
    x = images.astype(np.float64)
    if root:
        x = np.sqrt(x)
    n, h, w = x.shape
    rows, cols = h // cell, w // cell
    down, right = np.zeros_like(x), np.zeros_like(x)
    down[:, 1:-1] = x[:, 2:] - x[:, :-2]
    right[:, :, 1:-1] = x[:, :, 2:] - x[:, :, :-2]
    at = np.flatnonzero((down != 0) | (right != 0))  # จุดที่ความสว่างไม่เปลี่ยนมีแรงเป็น 0 ข้ามได้
    down, right = down.ravel()[at], right.ravel()[at]
    way = np.minimum(np.rad2deg(np.arctan2(down, right)) % 180 // 20, 8).astype(np.int64)
    image, y, z = at // (h * w), at // w % h // cell, at % w // cell
    inside = (y < rows) & (z < cols)
    place = ((image * rows + y) * cols + z) * 9 + way
    cells = np.bincount(place[inside], np.hypot(down, right)[inside], n * rows * cols * 9).reshape(n, rows, cols, 9) / cell ** 2
    blocks = np.stack([np.stack([cells[:, i:rows - 1 + i, j:cols - 1 + j] for j in (0, 1)], 3) for i in (0, 1)], 3)  # (ภาพ, กลุ่ม, กลุ่ม, 2, 2, 9)

    def even(b):
        return b / np.sqrt(np.square(b).sum((3, 4, 5), keepdims=True) + 1e-10)
    return even(np.minimum(even(blocks), .2)).reshape(n, -1).astype(np.float32)


def features(img, size, cell):
    """HOG ของทั้งหน้า img: ภาพ BGR ขนาดใดก็ได้"""
    return hog(cv2.cvtColor(letterbox(img, size), cv2.COLOR_BGR2GRAY)[None], cell, root=True)[0]


def line_hog(line):
    """HOG ของหนึ่งบรรทัดจาก lines.py"""
    return hog(line[None], LINE_CELL)[0]


def title_scores(reader, hogs, empty):
    """hogs: (ภาพ, บรรทัด, HOG) คืนคะแนนสูงสุดของชื่อเอกสารแต่ละแบบในภาพนั้น ต่อด้วยคะแนนของบรรทัดแรกที่เป็นชื่อเอกสาร
    เพราะถ้ามีสองชื่อ ชื่อแรกคือคำตอบ บรรทัดว่าง (empty) ไม่นับ"""
    n, k, d = hogs.shape
    p = reader.predict_proba(hogs.reshape(n * k, d)).reshape(n, k, -1)[..., 1:]
    p = np.where(empty[..., None], 0, p)
    named = p.sum(2) > .5
    first = p[np.arange(n), named.argmax(1)] * named.any(1)[:, None]
    return np.hstack([p.max(1), first]).astype(np.float32)


def word_scores(readers, hogs, empty):
    """คำในบรรทัดชวนให้นึกถึงเอกสารประเภทใด รวมจากทุกบรรทัดในภาพ คืน 2 ตัวต่อประเภทเอกสาร
    ครึ่งแรกคือคะแนนรวม (log) ที่ทุกบรรทัดช่วยกันโหวต ครึ่งหลังคือบรรทัดที่ชัดที่สุดของแต่ละประเภท
    readers มี 2 ตัว ใช้ค่าเฉลี่ย"""
    n, k, d = hogs.shape
    count = np.maximum((~empty).sum(1), 1)[:, None]
    total = 0
    for reader in readers:
        p = reader.predict_proba(hogs.reshape(n * k, d)).reshape(n, k, -1)
        vote = np.log(np.maximum(p, .02))
        vote = np.where(empty[..., None], 0, vote - vote.mean(-1, keepdims=True)).sum(1) / np.sqrt(count) / 4
        total = total + np.hstack([vote, np.where(empty[..., None], 0, p).max(1)])
    return (total / len(readers)).astype(np.float32)


def join(page_hog, text, scale):
    """ต่อ HOG ของทั้งหน้ากับคะแนนจากตัวหนังสือ (ชื่อเอกสารและคำในเนื้อหา) เป็นแถวเดียว"""
    return np.hstack([page_hog, text * scale]).astype(np.float32)


class SureSVM:
    """SVM หลายประเภทเทียบกันทีละคู่ (45 คู่) แต่ละคู่ให้คะแนนตามระยะห่างจากเส้นแบ่ง ไม่ใช่แค่แพ้หรือชนะ
    แล้วแปลงเป็นความมั่นใจด้วยค่า heat ตัวเดียวที่เลือกจากชุด val ให้ตรงกับโอกาสถูกจริง"""
    def __init__(self, model, heat=.14):
        self.model, self.heat = model, heat

    def margins(self, x):
        pairs = np.tanh(self.model.decision_function(x))
        n = len(self.model.classes_)
        out = np.zeros((len(x), n))
        for k, (i, j) in enumerate((i, j) for i in range(n) for j in range(i + 1, n)):
            out[:, i] += pairs[:, k] / (n - 1)
            out[:, j] -= pairs[:, k] / (n - 1)
        return out

    def chance(self, margins):
        e = np.exp((margins - margins.max(1, keepdims=True)) / self.heat)
        return e / e.sum(1, keepdims=True)

    def predict_proba(self, x):
        return self.chance(self.margins(x))
