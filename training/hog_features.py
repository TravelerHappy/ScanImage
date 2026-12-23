"""HOG: สรุปทิศทางของเส้นและขอบในแต่ละช่องของภาพเป็นตัวเลข (คำนวณด้วยสูตรตายตัว ไม่ได้เรียนรู้ และไม่ใช่ CNN)"""
import os
from concurrent.futures import ProcessPoolExecutor
from functools import partial

import cv2
import numpy as np
from skimage.feature import hog

from common import letterbox

HOG_CONFIG = dict(size=256, cell=32)  # เลือกจากคะแนนชุด val และการกันหน้าตาไว้ 1 แบบจากชุด train


def hog_one(img, size, cell):
    """img: ภาพ BGR ขนาดใดก็ได้"""
    gray = cv2.cvtColor(letterbox(img, size), cv2.COLOR_BGR2GRAY)
    return hog(gray, orientations=9, pixels_per_cell=(cell, cell), cells_per_block=(2, 2),
               block_norm="L2-Hys", transform_sqrt=True).astype(np.float32)


def hog_many(images, size, cell):
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        return np.stack(list(pool.map(partial(hog_one, size=size, cell=cell), images, chunksize=64)))
