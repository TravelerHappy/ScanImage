"""HOG: สรุปทิศทางของเส้นและขอบในแต่ละช่องของภาพเป็นตัวเลข (คำนวณด้วยสูตรตายตัว ไม่ได้เรียนรู้ และไม่ใช่ CNN)"""
import cv2
import numpy as np
from skimage.feature import hog

from common import letterbox

HOG_CONFIG = dict(size=256, cell=32)  # เลือกจากคะแนนชุด val และการกันหน้าตาไว้ 1 แบบจากชุด train
TITLE_SCALE = 2.5  # น้ำหนักของคะแนนชื่อเอกสารเทียบกับ HOG มีผลกับ SVM เท่านั้น


def features(img, size, cell):
    """HOG ของทั้งหน้า img: ภาพ BGR ขนาดใดก็ได้"""
    gray = cv2.cvtColor(letterbox(img, size), cv2.COLOR_BGR2GRAY)
    return hog(gray, orientations=9, pixels_per_cell=(cell, cell), cells_per_block=(2, 2),
               block_norm="L2-Hys", transform_sqrt=True).astype(np.float32)


def line_hog(line):
    """HOG ของหนึ่งบรรทัดจาก lines.py"""
    return hog(line, orientations=9, pixels_per_cell=(8, 8), cells_per_block=(2, 2), block_norm="L2-Hys").astype(np.float32)


def title_scores(reader, hogs, empty):
    """hogs: (ภาพ, บรรทัด, HOG) คืนคะแนนสูงสุดของชื่อเอกสารแต่ละแบบในภาพนั้น บรรทัดว่าง (empty) ไม่นับ"""
    n, k, d = hogs.shape
    p = reader.predict_proba(hogs.reshape(n * k, d)).reshape(n, k, -1)[..., 1:]
    return np.where(empty[..., None], 0, p).max(1).astype(np.float32)


def join(page_hog, titles, scale):
    """ต่อ HOG ของทั้งหน้ากับคะแนนชื่อเอกสารเป็นแถวเดียว"""
    return np.hstack([page_hog, titles * scale]).astype(np.float32)
