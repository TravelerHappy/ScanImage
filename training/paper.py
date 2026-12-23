"""หากระดาษในภาพถ่ายแล้วดัดให้ตรง ใช้การประมวลผลภาพแบบดั้งเดิม ไม่มีการเรียนรู้และไม่ใช่ CNN

แนวคิด: พื้นหลังมักแตะขอบภาพ จึงเดาสีพื้นหลังจากขอบ แล้วให้ GrabCut แยกกระดาษออกมา
พื้นหลังที่มีลาย (เสื่อ ผ้า) มีทั้งสีอ่อนและสีเข้มปนกัน รอบที่สองจึงวัด "ความหยาบ" ของพื้นผิวด้วย
ถ้าไม่มั่นใจว่าเจอกระดาษจริง จะคืนภาพเดิม"""
import cv2
import numpy as np

WORK = 160  # หากระดาษบนภาพย่อเพื่อให้เร็ว


def order(p):
    p = p.astype(np.float32)
    c = p.mean(0)
    p = p[np.argsort(np.arctan2(p[:, 1] - c[1], p[:, 0] - c[0]))]  # เรียงตามเข็มนาฬิกา
    return np.roll(p, -int(p.sum(1).argmin()), axis=0)  # เริ่มที่มุมซ้ายบน


def segment(small, side_free):
    """แยกกระดาษด้วย GrabCut แล้วคืน (คะแนนความเป็นสี่เหลี่ยม, มุมทั้ง 4) หรือ None"""
    sh, sw = small.shape[:2]
    m = np.full((sh, sw), cv2.GC_PR_BGD, np.uint8)
    m[sh // 5:-(sh // 5), sw // 5:-(sw // 5)] = cv2.GC_PR_FGD
    b = max(2, round(.025 * max(sh, sw)))
    m[:, :b], m[:, -b:] = cv2.GC_BGD, cv2.GC_BGD
    # ใบเสร็จยาวมักล้นขอบบนและล่าง จึงไม่บังคับให้สองขอบนั้นเป็นพื้นหลังในรอบที่สอง
    if side_free:
        m[:, sw // 3:-(sw // 3)] = cv2.GC_PR_FGD
    else:
        m[:b], m[-b:] = cv2.GC_BGD, cv2.GC_BGD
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
    hull, area = cv2.convexHull(c), cv2.contourArea(c)
    box = cv2.boxPoints(cv2.minAreaRect(hull))
    fill = area / max(1., cv2.contourArea(box))
    # กระดาษต้องใหญ่พอ และมีรูปร่างใกล้สี่เหลี่ยม
    if area < .08 * sh * sw or area > .96 * sh * sw or fill < (.8 if side_free else .75):
        return None
    quad = cv2.approxPolyDP(hull, .04 * cv2.arcLength(hull, True), True)
    if len(quad) == 4 and cv2.contourArea(quad) > .85 * area:
        box = quad[:, 0]
    return order(np.asarray(box))


def texture_view(small):
    """ภาพ 3 ช่อง: ความสว่างสูงสุดรอบ ๆ, ความหยาบของพื้นผิว, และสีที่เบลอแล้ว"""
    g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    dark = cv2.blur(cv2.erode(cv2.medianBlur(g, 3), np.ones((9, 9), np.uint8)), (7, 7))  # มืดในบริเวณที่มีลายเข้ม
    f = g.astype(np.float32)
    rough = np.sqrt(np.maximum(cv2.blur(f * f, (13, 13)) - cv2.blur(f, (13, 13)) ** 2, 0))
    sat = cv2.blur(cv2.cvtColor(small, cv2.COLOR_BGR2HSV)[..., 1], (9, 9))
    return cv2.merge([dark, np.clip(rough * 3, 0, 255).astype(np.uint8), sat])


def find_paper(img):
    """คืนมุมทั้ง 4 ของกระดาษ หรือ None ถ้าไม่พบ"""
    h, w = img.shape[:2]
    k = WORK / max(h, w)
    raw = cv2.resize(img, (max(16, round(w * k)), max(16, round(h * k))), interpolation=cv2.INTER_AREA)
    # ขอบภาพขาวสะอาดอยู่แล้ว แปลว่าเป็นไฟล์หรือภาพสแกนที่กระดาษเต็มภาพ ถ้าตัดอีกจะเสียหัวกระดาษไป
    hsv = cv2.cvtColor(raw, cv2.COLOR_BGR2HSV)
    white = (hsv[..., 2] > 225) & (hsv[..., 1] < 40)
    for d in (0, 3, 6, 9):  # เผื่อมีกรอบหรือเงาบาง ๆ รอบนอก
        r = white[d:len(white) - d, d:white.shape[1] - d]
        if np.concatenate([r[:3].ravel(), r[-3:].ravel(), r[:, :3].ravel(), r[:, -3:].ravel()]).mean() > .4:
            return None
    # ลบตัวหนังสือออกจากกระดาษก่อน เพื่อให้กระดาษเป็นสีเรียบ
    q = segment(cv2.morphologyEx(raw, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8)), False)
    if q is None:
        rough_edge = texture_view(raw)[..., 1]
        side = np.concatenate([rough_edge[:, :12].ravel(), rough_edge[:, -12:].ravel()])
        if np.median(side) > 40:  # ลองรอบที่สองเฉพาะเมื่อขอบซ้ายขวามีลายชัด
            q = segment(texture_view(raw), True)
    return None if q is None else q / k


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
