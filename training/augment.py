"""สุ่มดัดแปลงภาพระหว่างเทรน ใช้ร่วมกันทั้ง 3 โมเดล"""
import cv2
import numpy as np


def augment(img, seed):
    """สุ่มหมุน ย่อขยาย เลื่อน บิดมุม และเปลี่ยนแสงสี เพื่อให้โมเดลไม่ท่องจำภาพเดิม (ไม่กลับซ้ายขวา เพราะตัวหนังสือจะผิด)"""
    g = np.random.default_rng(seed)
    n = img.shape[0]
    a, s = np.deg2rad(g.normal(0, 5)), g.uniform(.8, 1.2)
    corners = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * n / 2
    moved = (corners + g.uniform(-.05, .05, (4, 2)) * n) * s
    moved = moved @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + n / 2 + g.uniform(-.06, .06, 2) * n
    m = cv2.getPerspectiveTransform(np.float32(corners + n / 2), np.float32(moved))
    out = cv2.warpPerspective(img, m, (n, n), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    if g.random() < .3:
        out[:] = out.mean(2, keepdims=True)
    out = (out - 128) * g.uniform(.7, 1.3) + 128 + g.uniform(-25, 25) + g.uniform(-12, 12, 3)
    return np.clip(out, 0, 255).astype(np.uint8)
