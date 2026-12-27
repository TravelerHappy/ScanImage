"""หาบรรทัดตัวหนังสือด้วยการประมวลผลภาพแบบดั้งเดิม แล้วตัดแต่ละบรรทัดมาขยายให้สูงเท่ากัน
ชื่อเอกสารมักเป็นบรรทัดตัวใหญ่ใกล้หัวกระดาษ ส่วนคำในเนื้อหา (เช่น "เงินเดือน" "เลขมิเตอร์") ช่วยเมื่อมองไม่เห็นชื่อเอกสาร
จึงเก็บบรรทัดตัวใหญ่จากหัวกระดาษก่อน แล้วเติมจากส่วนหลัก ถ้ายังไม่ครบ (เช่น ใบเสร็จยาวที่หัวกระดาษถูกเบลอ) จึงดูส่วนล่าง
บรรทัดที่เป็นจำนวนเงินล้วนอยู่ท้ายสุด เพราะเอกสารทุกประเภทมีเหมือนกัน และเคยแย่งที่ของคำสำคัญอย่าง "รวมเงินที่ต้องชำระ" """
import cv2
import numpy as np

COUNT, FROM_TOP = 16, 10  # จำนวนบรรทัดที่เก็บ และจำนวนที่มาจากหัวกระดาษ
LINE_H, LINE_W = 32, 160
STRIP_W = 720
TOP_SHARE, MAIN_SHARE, STRIP_SHARE = .5, 1.1, 2.4  # ความสูงของหัวกระดาษ ส่วนหลัก และส่วนที่ดูทั้งหมด เทียบกับความกว้าง


def letters_of(ink):
    """ขาวเฉพาะจุดที่น่าจะเป็นตัวอักษร ตัดเส้นตาราง โลโก้ และจุดรบกวนทิ้ง"""
    level = max(16, .7 * cv2.threshold(ink[ink > 8] if (ink > 8).any() else ink, 0, 255, cv2.THRESH_OTSU)[0])
    n, label, s, _ = cv2.connectedComponentsWithStats((ink > level).astype(np.uint8))
    x, y, cw, ch, area = s.T
    letter = (ch >= 6) & (ch <= 60) & (cw <= 6 * ch) & (cw >= 2) & (area >= 10) & (area < .75 * cw * ch + 40)
    letter[0] = False
    letter &= ~((cw > 38) & (ch > 38))  # โลโก้
    return letter[label].astype(np.uint8)


def tilt(letters):
    """ความชันของบรรทัด: ลองเอียงภาพหลายองศา องศาที่ถูกต้องทำให้แถวมีหมึกแน่นสลับกับแถวว่างชัดที่สุด"""
    small = cv2.resize(letters * 255, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA).astype(np.float32)
    h, w = small.shape
    small = np.add.reduceat(small, np.arange(0, w, 8), axis=1)  # รวมทุก 8 คอลัมน์ให้คำนวณเร็ว
    middle, y = np.arange(small.shape[1]) * 8 + 4 - w / 2, np.arange(h)
    slopes = np.tan(np.deg2rad(np.arange(-12, 12.1, .75)))
    room = w  # เผื่อแถวที่เลื่อนออกนอกภาพ
    sharp = [np.square(np.diff(np.bincount((y[:, None] - np.round(k * middle).astype(int) + room).ravel(), small.ravel(), h + 2 * room))).sum() for k in slopes]
    best = int(np.argmax(sharp))
    return float(slopes[best]) if sharp[best] > 1.1 * sharp[len(slopes) // 2] else 0.


def split(letters, box):
    """แยกกล่องที่มีหลายบรรทัดติดกัน ตรงแถวที่แทบไม่มีหมึก"""
    x, y, w, h = box
    rows = letters[y:y + h, x:x + w].sum(1).astype(np.float32)
    a, b = round(.25 * h), round(.75 * h)
    if h < 26 or b - a < 2:
        return [box]
    cut_at = a + int(rows[a:b].argmin())
    if rows[cut_at] > .12 * rows.max() or min(rows[:cut_at].max(), rows[cut_at:].max()) < .4 * rows.max():
        return [box]
    return split(letters, (x, y, w, cut_at)) + split(letters, (x, y + cut_at, w, h - cut_at))


def reading_order(found):
    """เรียงตัวใหญ่ก่อน แต่บรรทัดที่ขนาดใกล้กันเรียงจากบนลงล่าง ชื่อเอกสารที่ขึ้นสองบรรทัดจึงไม่สลับกัน"""
    out = []
    while found:
        n = sum(f[0] >= .8 * found[0][0] for f in found)  # found เรียงจากใหญ่ไปเล็กมาแล้ว
        out += sorted(found[:n], key=lambda f: f[1][1])
        found = found[n:]
    return [b for _, b in out]


def amount(ink, box):
    """บรรทัดนี้เป็นจำนวนเงินล้วนหรือไม่ เช่น 1,234.50 ดูจากตัวเลขที่สูงเท่ากันหมด และมีจุดหรือลูกน้ำเล็ก ๆ คั่นที่ฐาน"""
    x0, y0, x1, y1 = box
    a = cv2.resize(ink[y0:y1, x0:x1], None, fx=48 / (y1 - y0), fy=48 / (y1 - y0), interpolation=cv2.INTER_CUBIC)
    s = cv2.connectedComponentsWithStats((a > .45 * max(30, np.percentile(a, 98))).astype(np.uint8))[2][1:]
    s = s[(s[:, 4] >= 5) & (s[:, 2] < 4 * s[:, 3]) & (s[:, 1] + s[:, 3] > 12) & (s[:, 1] < 44)]  # ไม่นับเส้นตารางและเศษของบรรทัดข้างเคียง
    if len(s) < 3:
        return False
    x, y, w, h, _ = s.T
    size, end, foot = np.percentile(h, 80), x + w, y + h
    tall = h > .6 * size
    if tall.sum() < 2 or w[tall].sum() < 1.5 * size or end.max() - x.min() > 9 * size:  # ยาวกว่านี้คือข้อความ
        return False
    base, top = np.median(foot[tall]), np.median(y[tall])
    even = (np.abs(foot[tall] - base) < .15 * size) & (np.abs(y[tall] - top) < .15 * size)
    low = ~tall & (y > base - .35 * size) & (w < .4 * size)
    high = ~tall & ~low & (foot < top + .25 * size)  # สระบนและวรรณยุกต์ ตัวเลขไม่มี
    other = ~tall & ~low & ~high
    between = any(w[i] > .07 * size and (end[tall] <= x[i] + 2).any() and (x[tall] >= end[i] - 2).any()
                  and not ((x[tall] + 2 < x[i]) & (end[tall] - 2 > end[i])).any() for i in np.flatnonzero(low))
    return bool(even.mean() >= .85 and between and not high.any() and other.sum() <= .15 * tall.sum() + .5)


def find_lines(paper):
    """คืน (ภาพความเข้มของตัวหนังสือที่แก้เอียงแล้ว, [(x0, y0, x1, y1), ...], ตารางแปลงพิกัดจาก paper)"""
    h, w = paper.shape[:2]
    k = STRIP_W / w
    top = paper[:max(8, min(h, round(w * STRIP_SHARE)))]
    gray = cv2.resize(cv2.cvtColor(top, cv2.COLOR_BGR2GRAY), (STRIP_W, max(8, round(top.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    ink = cv2.absdiff(gray, cv2.medianBlur(gray, 45))  # ใช้ได้ทั้งตัวเข้มบนพื้นอ่อนและตัวอ่อนบนพื้นเข้ม
    letters = letters_of(ink)
    slope = tilt(letters)
    move = np.float32([[1, 0, 0], [-slope, 1, slope * STRIP_W / 2]])
    if slope:
        ink = cv2.warpAffine(ink, move, ink.shape[::-1], flags=cv2.INTER_LINEAR)
        letters = letters_of(ink)
    joined = cv2.morphologyEx(letters, cv2.MORPH_CLOSE, np.ones((1, 19), np.uint8))
    found = []
    for whole in cv2.connectedComponentsWithStats(joined)[2][1:, :4]:
        for x, y, cw, ch in split(letters, tuple(int(v) for v in whole)):
            if ch < 9 or cw < 2.2 * ch or cw < 36:
                continue
            rows = letters[y:y + ch, x:x + cw].mean(1)
            body = (rows > .5 * np.sort(rows)[-max(1, ch // 3):].mean()).sum()  # ความสูงของตัวอักษร ไม่นับสระและวรรณยุกต์
            found.append((body * min(1, cw / 90), (max(0, x - 4), max(0, y - round(.3 * ch)), min(STRIP_W, x + cw + 4), min(len(gray), y + ch + round(.12 * ch)))))
    found.sort(key=lambda f: -f[0])
    figures = [f for f in found[:60] if amount(ink, f[1])]
    found = [f for f in found if f not in figures]
    first = [f for f in found if f[1][1] < TOP_SHARE * STRIP_W][:FROM_TOP]
    main = [f for f in found if f not in first and f[1][3] <= MAIN_SHARE * STRIP_W]
    low = [f for f in found if f not in first and f[1][3] > MAIN_SHARE * STRIP_W]
    return ink, (reading_order(first) + reading_order(main) + reading_order(low) + reading_order(figures))[:COUNT], move @ np.diag([k, k, 1.])


def too_long(box):
    """บรรทัดนี้ยาวเกินกว่าจะเห็นครบใน cut"""
    return (box[2] - box[0]) * LINE_H / (box[3] - box[1]) > 1.1 * LINE_W


def cut(ink, box, whole=False):
    """ตัดหนึ่งบรรทัด ปรับให้สูง 32 พิกเซลและความเข้มเต็มช่วง ถ้ายาวเกินให้เก็บช่วงต้น หรือบีบให้เห็นทั้งบรรทัดถ้า whole"""
    x0, y0, x1, y1 = box
    a = ink[y0:y1, x0:x1]
    a = cv2.resize(a, (LINE_W if whole else max(1, round(a.shape[1] * LINE_H / a.shape[0])), LINE_H), interpolation=cv2.INTER_AREA if a.shape[0] > LINE_H else cv2.INTER_LINEAR)[:, :LINE_W]
    out = np.zeros((LINE_H, LINE_W), np.uint8)
    out[:, :a.shape[1]] = np.clip(a * (255 / max(30, np.percentile(a, 98))), 0, 255)
    return out


def text_lines(paper):
    """คืนภาพขาวดำ (COUNT, 32, 160) บรรทัดที่หาไม่พบเป็นภาพดำ
    ถ้าใน 3 บรรทัดแรกมีบรรทัดยาว ช่องท้าย ๆ จะเป็นภาพทั้งบรรทัดแบบบีบ เพื่อให้เห็นชื่อที่สอง เช่น ใบส่งของ/ใบกำกับภาษี"""
    out = np.zeros((COUNT, LINE_H, LINE_W), np.uint8)
    ink, boxes, _ = find_lines(paper)
    for i, b in enumerate(boxes):
        out[i] = cut(ink, b)
    for i, b in enumerate(b for b in boxes[:3] if too_long(b)):
        out[COUNT - 1 - i] = cut(ink, b, whole=True)
    return out
