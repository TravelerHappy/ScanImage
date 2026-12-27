"""ขั้นเตรียมภาพที่ใช้เหมือนกันทั้งตอนเทรนและบนเว็บ
ขยายกระดาษที่ถ่ายจากไกล -> หากระดาษ -> หมุนให้ตั้งตรง -> ย่อภาพ"""
import cv2
import numpy as np

from common import letterbox
from orient import turn

STORED_SIZE = 1600  # ภาพใหญ่กว่านี้ถูกย่อก่อน ใหญ่พอให้อ่านชื่อเอกสารในภาพถ่ายได้
PAGE_SIZE = 224
FAR = .3  # กระดาษที่กินพื้นที่น้อยกว่านี้ของภาพถือว่าถ่ายจากไกล


def shrink(img):
    k = STORED_SIZE / max(img.shape[:2])
    if k >= 1:
        return img
    h, w = img.shape[:2]
    return cv2.resize(img, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)


def zoom(img, finder):
    """ถ้ากระดาษอยู่ไกล ตัดเฉพาะบริเวณกระดาษจากภาพขนาดเดิม ตัวหนังสือจึงไม่ถูกย่อไปพร้อมพื้นหลังจนอ่านไม่ได้"""
    small = shrink(img)
    q = finder.find(small)
    if q is None or cv2.contourArea(q) > FAR * small.shape[0] * small.shape[1]:
        return img
    size, room = np.array(img.shape[1::-1]), np.ptp(q, axis=0) * .12
    k = size / small.shape[1::-1]
    (x0, y0), (x1, y1) = np.clip([(q.min(0) - room) * k, (q.max(0) + room) * k], 0, size).round().astype(int)
    return img[y0:y1, x0:x1]


def page(img):
    return letterbox(img, PAGE_SIZE)


def even_light(img):
    """ทำให้แสงเสมอกันทั้งภาพ เงาและมุมมืดจะจางลง"""
    small = cv2.resize(img, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)
    light = cv2.medianBlur(cv2.dilate(small, np.ones((9, 9))), 21)
    return cv2.divide(img, cv2.resize(light, img.shape[1::-1]), scale=235)


def tilt(img, degrees=3):
    """เอียงภาพเล็กน้อยโดยไม่ตัดมุมทิ้ง พื้นที่ว่างเติมด้วยสีขอบบนของภาพ"""
    h, w = img.shape[:2]
    m = cv2.getRotationMatrix2D((w / 2, h / 2), degrees, 1)
    c, s = abs(m[0, 0]), abs(m[0, 1])
    size = int(np.ceil(w * c + h * s)), int(np.ceil(w * s + h * c))
    m[:, 2] += (size[0] - w) / 2, (size[1] - h) / 2
    fill = np.median(img[:8].reshape(-1, 3), axis=0).tolist()
    return cv2.warpAffine(img, m, size, flags=cv2.INTER_CUBIC, borderValue=fill)


def views(img, finder):
    """ภาพเดียวกัน 4 แบบ คือภาพเดิม ปรับแสง เอียงเล็กน้อย และย่อ เมื่อเฉลี่ยคำตอบแล้วจะพลาดเพราะแสงหรือมุมถ่ายน้อยลง"""
    img = shrink(zoom(img, finder))
    return img, even_light(img), tilt(img), cv2.resize(img, None, fx=.7, fy=.7, interpolation=cv2.INTER_AREA)


def clean(img, finder, upright):
    """คืน (ภาพเต็ม, ภาพเฉพาะกระดาษ, บรรทัดตัวหนังสือ) ที่ตั้งตรงแล้ว ถ้าหากระดาษไม่เจอ ทั้งสองภาพจะเป็นภาพเดียวกัน"""
    img = shrink(img)
    paper = finder.straighten(img)
    k, lines = upright.turns(paper)
    full = turn(img, k)
    return full, (full if paper is img else turn(paper, k)), lines
