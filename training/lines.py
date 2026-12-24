"""หาบรรทัดตัวหนังสือบนหัวกระดาษด้วยการประมวลผลภาพแบบดั้งเดิม แล้วตัดแต่ละบรรทัดมาขยายให้สูงเท่ากัน
ชื่อเอกสารมักเป็นบรรทัดที่ตัวใหญ่ที่สุด จึงเรียงจากตัวใหญ่ไปเล็กแล้วเก็บไว้ไม่กี่บรรทัดแรก"""
import cv2
import numpy as np

COUNT = 6                 # จำนวนบรรทัดที่เก็บ
LINE_H, LINE_W = 32, 160
STRIP_W, STRIP_SHARE = 720, .5  # ดูเฉพาะแถบบนสูงครึ่งหนึ่งของความกว้าง


def find_lines(paper):
    """คืน (ภาพความเข้มของตัวหนังสือ, [(x0, y0, x1, y1), ...]) เรียงจากตัวใหญ่ไปเล็ก"""
    h, w = paper.shape[:2]
    top = paper[:max(8, min(h, round(w * STRIP_SHARE)))]
    k = STRIP_W / w
    gray = cv2.resize(cv2.cvtColor(top, cv2.COLOR_BGR2GRAY), (STRIP_W, max(8, round(top.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    ink = cv2.absdiff(gray, cv2.medianBlur(gray, 45))  # ใช้ได้ทั้งตัวเข้มบนพื้นอ่อนและตัวอ่อนบนพื้นเข้ม
    level = max(16, .7 * cv2.threshold(ink[ink > 8] if (ink > 8).any() else ink, 0, 255, cv2.THRESH_OTSU)[0])
    n, label, s, _ = cv2.connectedComponentsWithStats((ink > level).astype(np.uint8))
    x, y, cw, ch, area = s.T
    letter = (ch >= 6) & (ch <= 60) & (cw <= 6 * ch) & (cw >= 2) & (area >= 10) & (area < .75 * cw * ch + 40)
    letter[0] = False
    letter &= ~((cw > 38) & (ch > 38))  # โลโก้
    letters = letter[label].astype(np.uint8)
    joined = cv2.morphologyEx(letters, cv2.MORPH_CLOSE, np.ones((1, 19), np.uint8))
    n, label, s, _ = cv2.connectedComponentsWithStats(joined)
    found = []
    for x, y, cw, ch, area in s[1:]:
        if ch < 9 or cw < 2.2 * ch or cw < 36:
            continue
        rows = letters[y:y + ch, x:x + cw].mean(1)
        body = (rows > .5 * np.sort(rows)[-max(1, ch // 3):].mean()).sum()  # ความสูงของตัวอักษร ไม่นับสระและวรรณยุกต์
        found.append((body * min(1, cw / 90), (max(0, x - 4), max(0, y - round(.3 * ch)), min(STRIP_W, x + cw + 4), min(len(gray), y + ch + round(.12 * ch)))))
    found.sort(key=lambda f: -f[0])
    return ink, [b for _, b in found[:COUNT]]


def cut(ink, box):
    """ตัดหนึ่งบรรทัด ปรับให้สูง 32 พิกเซลและความเข้มเต็มช่วง ถ้ายาวเกินให้เก็บช่วงต้น"""
    x0, y0, x1, y1 = box
    a = ink[y0:y1, x0:x1]
    a = cv2.resize(a, (max(1, round(a.shape[1] * LINE_H / a.shape[0])), LINE_H), interpolation=cv2.INTER_AREA if a.shape[0] > LINE_H else cv2.INTER_LINEAR)[:, :LINE_W]
    out = np.zeros((LINE_H, LINE_W), np.uint8)
    out[:, :a.shape[1]] = np.clip(a * (255 / max(30, np.percentile(a, 98))), 0, 255)
    return out


def text_lines(paper):
    """คืนภาพขาวดำ (COUNT, 32, 160) บรรทัดที่หาไม่พบเป็นภาพดำ"""
    out = np.zeros((COUNT, LINE_H, LINE_W), np.uint8)
    ink, boxes = find_lines(paper)
    for i, b in enumerate(boxes):
        out[i] = cut(ink, b)
    return out
