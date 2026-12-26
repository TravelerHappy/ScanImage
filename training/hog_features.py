"""HOG: สรุปทิศทางของเส้นและขอบในแต่ละช่องของภาพเป็นตัวเลข (คำนวณด้วยสูตรตายตัว ไม่ได้เรียนรู้ และไม่ใช่ CNN)"""
import cv2
import numpy as np
from skimage.feature import hog
from sklearn.calibration import CalibratedClassifierCV
from sklearn.svm import SVC

from common import letterbox

HOG_CONFIG = dict(size=256, cell=32)  # เลือกจากคะแนนชุด val และการกันหน้าตาไว้ 1 แบบจากชุด train
TITLE_SCALE = 2.5  # น้ำหนักของคะแนนจากตัวหนังสือเทียบกับ HOG มีผลกับ SVM เท่านั้น


def features(img, size, cell):
    """HOG ของทั้งหน้า img: ภาพ BGR ขนาดใดก็ได้"""
    gray = cv2.cvtColor(letterbox(img, size), cv2.COLOR_BGR2GRAY)
    return hog(gray, orientations=9, pixels_per_cell=(cell, cell), cells_per_block=(2, 2),
               block_norm="L2-Hys", transform_sqrt=True).astype(np.float32)


def line_hog(line):
    """HOG ของหนึ่งบรรทัดจาก lines.py"""
    return hog(line, orientations=9, pixels_per_cell=(8, 8), cells_per_block=(2, 2), block_norm="L2-Hys").astype(np.float32)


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


def quick(model):
    """ให้ SVM ทุกตัวในโมเดลคำนวณด้วยการคูณเมทริกซ์ แทนการวนทีละ support vector ของ scikit-learn สูตรเดียวกัน คำตอบเท่าเดิม แต่เร็วกว่าราว 4 เท่า"""
    if isinstance(model, SVC):
        s, gamma, coef = model.support_vectors_, model._gamma, model._dual_coef_
        length, ends, n = (s * s).sum(1), np.r_[0, np.cumsum(model._n_support)], len(model.classes_)

        def decide(x):
            near = np.exp(-gamma * np.maximum((x * x).sum(1)[:, None] + length - 2 * x @ s.T, 0))
            part = [near[:, a:b] @ coef[:, a:b].T for a, b in zip(ends[:-1], ends[1:])]  # ประเภทละชุด (ภาพ, คู่แข่ง)
            return np.stack([part[i][:, j - 1] + part[j][:, i] for i in range(n) for j in range(i + 1, n)], 1) + model._intercept_
        model._dense_decision_function = decide
    elif isinstance(model, (list, tuple)):
        for m in model:
            quick(m)
    elif isinstance(model, SureSVM):
        quick(model.model)
    elif isinstance(model, CalibratedClassifierCV):
        for m in model.calibrated_classifiers_:
            quick(m.estimator)
    elif hasattr(model, "steps"):
        for _, m in model.steps:
            quick(m)
    return model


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


class SureBoost:
    """LightGBM ที่ปรับความมั่นใจให้ตรงกับโอกาสถูกจริงด้วยค่าเดียว (heat) โดยไม่เปลี่ยนลำดับคำตอบ"""
    def __init__(self, model, heat=1.):
        self.model, self.heat = model, heat

    def margins(self, x):
        return self.model.predict(x, raw_score=True)

    def chance(self, margins):
        e = np.exp((margins - margins.max(1, keepdims=True)) / self.heat)
        return e / e.sum(1, keepdims=True)

    def predict_proba(self, x):
        return self.chance(self.margins(x))
