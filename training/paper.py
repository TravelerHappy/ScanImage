"""หากระดาษในภาพถ่ายแล้วดัดให้ตรง

finder.py (transformer ขนาดเล็กที่เทรนเอง ไม่ใช่ CNN) บอกว่าจุดไหนเป็นกระดาษ แล้วไฟล์นี้หามุมทั้ง 4 จากรูปร่างที่ได้
ถ้าไม่มั่นใจว่าเจอกระดาษจริง จะคืนภาพเดิม"""
from pathlib import Path

import cv2
import numpy as np

SIZE = 192  # ภาพที่ส่งให้ finder เท่ากับ finder.SIZE
MARGIN = .008  # เผื่อขอบกระดาษออกไปเล็กน้อย ตัวหนังสือที่ชิดขอบจะได้ไม่หาย


def order(p):
    p = p.astype(np.float32)
    c = p.mean(0)
    p = p[np.argsort(np.arctan2(p[:, 1] - c[1], p[:, 0] - c[0]))]  # เรียงตามเข็มนาฬิกา
    return np.roll(p, -int(p.sum(1).argmin()), axis=0)  # เริ่มที่มุมซ้ายบน


def corners(p, w, h):
    """p: ความมั่นใจว่าเป็นกระดาษ (192, 192) คืนมุมทั้ง 4 ในภาพขนาด w x h หรือ None ถ้ากระดาษเต็มภาพหรือรูปร่างไม่น่าใช่กระดาษ"""
    k = 400 / max(w, h)
    p = cv2.resize(p, (max(16, round(w * k)), max(16, round(h * k))), interpolation=cv2.INTER_LINEAR)
    on = cv2.morphologyEx((p > .5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    contours = cv2.findContours(on, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]
    if not contours:
        return None
    c = max(contours, key=cv2.contourArea)
    hull, area = cv2.convexHull(c), cv2.contourArea(c)
    if not .04 * on.size < area < .96 * on.size:
        return None
    box = cv2.boxPoints(cv2.minAreaRect(hull))
    quad = cv2.approxPolyDP(hull, .03 * cv2.arcLength(hull, True), True)
    if len(quad) == 4 and cv2.contourArea(quad) > .95 * area:
        box = quad[:, 0]
    if area < .72 * cv2.contourArea(order(box)):
        return None
    q = order(box)
    q += (q - q.mean(0)) * 2 * MARGIN
    return np.clip(q, 0, [on.shape[1], on.shape[0]]).astype(np.float32) / np.float32([on.shape[1] / w, on.shape[0] / h])


class Paper:
    def __init__(self, folder=Path(__file__).parents[1] / "models"):
        import onnxruntime
        opts = onnxruntime.SessionOptions()
        opts.intra_op_num_threads = 1
        self.model = onnxruntime.InferenceSession(str(Path(folder) / "finder.onnx"), opts, providers=["CPUExecutionProvider"])

    def find(self, img):
        """คืนมุมทั้ง 4 ของกระดาษ หรือ None ถ้าไม่พบ หรือกระดาษเต็มภาพอยู่แล้ว"""
        x = cv2.resize(img, (SIZE, SIZE), interpolation=cv2.INTER_AREA)[None].astype(np.float32) / 255
        z = self.model.run(None, {"image": x})[0][0]
        return corners(1 / (1 + np.exp(-z)), img.shape[1], img.shape[0])

    def straighten(self, img):
        q = self.find(img)
        if q is None:
            return img
        w = int(max(np.linalg.norm(q[0] - q[1]), np.linalg.norm(q[3] - q[2])))
        h = int(max(np.linalg.norm(q[0] - q[3]), np.linalg.norm(q[1] - q[2])))
        if min(w, h) < 30:
            return img
        M = cv2.getPerspectiveTransform(q, np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
        return cv2.warpPerspective(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
