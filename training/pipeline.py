"""ขั้นเตรียมภาพที่ใช้เหมือนกันทั้งตอนเทรนและบนเว็บ
หากระดาษ -> หมุนให้ตั้งตรง -> ย่อภาพ"""
import cv2
import numpy as np

from common import letterbox
from orient import turn
from paper import straighten

STORED_SIZE = 768  # ภาพในชุดเทรนถูกย่อด้านยาวเหลือ 768 พิกเซลก่อนเสมอ
PAGE_SIZE = 224


def shrink(img):
    k = STORED_SIZE / max(img.shape[:2])
    if k >= 1:
        return img
    h, w = img.shape[:2]
    return cv2.resize(img, (max(1, round(w * k)), max(1, round(h * k))), interpolation=cv2.INTER_AREA)


def page(img):
    return letterbox(img, PAGE_SIZE)


def clean(img, upright):
    """คืน (ภาพเต็ม, ภาพเฉพาะกระดาษ) ที่ตั้งตรงแล้ว ถ้าหากระดาษไม่เจอ ทั้งสองภาพจะเป็นภาพเดียวกัน"""
    img = shrink(img)
    paper = straighten(img)
    k = upright.turns(paper)
    full = turn(img, k)
    return full, (full if paper is img else turn(paper, k))
