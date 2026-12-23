"""หากระดาษในภาพถ่ายแล้วดัดให้ตรง ใช้การประมวลผลภาพแบบดั้งเดิม ไม่มีการเรียนรู้และไม่ใช่ CNN

แนวคิด: พื้นหลังมักแตะขอบภาพ จึงเดาสีพื้นหลังจากขอบ แล้วให้ GrabCut แยกกระดาษออกมา
ถ้าไม่มั่นใจว่าเจอกระดาษจริง จะคืนภาพเดิม"""
import cv2
import numpy as np

WORK = 160  # หากระดาษบนภาพย่อเพื่อให้เร็ว


def order(p):
    p = p.astype(np.float32)
    s, d = p.sum(1), p[:, 1] - p[:, 0]
    return np.float32([p[s.argmin()], p[d.argmin()], p[s.argmax()], p[d.argmax()]])


def find_paper(img):
    """คืนมุมทั้ง 4 ของกระดาษ หรือ None ถ้าไม่พบ"""
    h, w = img.shape[:2]
    k = WORK / max(h, w)
    small = cv2.resize(img, (max(8, round(w * k)), max(8, round(h * k))), interpolation=cv2.INTER_AREA)
    # ลบตัวหนังสือออกจากกระดาษก่อน เพื่อให้กระดาษเป็นสีเรียบ
    small = cv2.morphologyEx(small, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    sh, sw = small.shape[:2]
    m = np.full((sh, sw), cv2.GC_PR_BGD, np.uint8)
    m[sh // 5:-(sh // 5), sw // 5:-(sw // 5)] = cv2.GC_PR_FGD
    b = max(2, round(.025 * max(sh, sw)))
    m[:b], m[-b:], m[:, :b], m[:, -b:] = (cv2.GC_BGD,) * 4
    m[int(sh * .42):int(sh * .58), int(sw * .42):int(sw * .58)] = cv2.GC_FGD
    cv2.setRNGSeed(0)
    try:
        cv2.grabCut(small, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    except cv2.error:
        return None
    fg = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.uint8)
    fg = cv2.morphologyEx(cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    contours = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[-2]
    if not contours:
        return None
    c = max(contours, key=cv2.contourArea)
    hull = cv2.convexHull(c)
    area = cv2.contourArea(c)
    box = cv2.boxPoints(cv2.minAreaRect(hull))
    box_area = cv2.contourArea(box)
    # กระดาษต้องใหญ่พอ และมีรูปร่างใกล้สี่เหลี่ยม
    if area < .08 * sh * sw or area < .75 * box_area:
        return None
    quad = cv2.approxPolyDP(hull, .04 * cv2.arcLength(hull, True), True)
    if len(quad) == 4 and cv2.contourArea(quad) > .85 * area:
        box = quad[:, 0]
    return order(np.asarray(box)) / k


def straighten(img):
    q = find_paper(img)
    if q is None:
        return img
    w = int(max(np.linalg.norm(q[0] - q[1]), np.linalg.norm(q[3] - q[2])))
    h = int(max(np.linalg.norm(q[0] - q[3]), np.linalg.norm(q[1] - q[2])))
    if min(w, h) < 30:
        return img
    M = cv2.getPerspectiveTransform(q, np.float32([[0, 0], [w, 0], [w, h], [0, h]]))
    return cv2.warpPerspective(img, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
