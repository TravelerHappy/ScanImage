"""Step 2: make clean documents look like screenshots, scans or phone photos.
usage: python effects.py <cleanDir> <outDir> [--again]
--again makes a second, different picture of every training document, so the models see one document in several lights.
The effect mix is the same for every type, so no type can be recognised by its background or lighting."""
import csv, sys, zlib
from functools import lru_cache, partial as with_options
from multiprocessing import Pool
from pathlib import Path
import cv2
import numpy as np


def smooth(g, n, h, w, lo, hi):
    """a soft random field: n control points per side, stretched to h x w"""
    return cv2.resize(g.uniform(lo, hi, (n, n)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)


def background(g, h, w):
    base = (g.integers(15, 235) + g.normal(0, 16, 3)).astype(np.float32)
    kind = g.integers(0, 7)
    if kind == 0:    # plain desk with a soft gradient
        ramp = np.linspace(-25, 25, w, dtype=np.float32)[None, :, None]
        img = np.broadcast_to(base + ramp, (h, w, 3)).copy()
    elif kind == 1:  # wood-like streaks
        streak = cv2.GaussianBlur(g.normal(0, 30, (h, 1)).astype(np.float32), (1, 9), 0)
        img = base + np.broadcast_to(streak[:, :, None], (h, w, 3)) + cv2.resize(g.normal(0, 9, (h // 4, 6)).astype(np.float32), (w, h))[..., None]
        if g.random() < .5:
            img = cv2.resize(cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE), (w, h))
    elif kind == 2:  # cloth or stone blotches
        img = base + cv2.resize(g.normal(0, 18, (int(g.integers(5, 40)), int(g.integers(5, 40)))).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)[..., None]
    elif kind == 3:  # woven mat or tiles: strong light/dark repeats
        s, other = int(g.integers(20, 90)), base + g.choice([-1, 1]) * g.uniform(40, 170)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        t = g.uniform(0, np.pi)
        u, v = xx * np.cos(t) + yy * np.sin(t), -xx * np.sin(t) + yy * np.cos(t)
        m = (np.sin(u * np.pi / s) * np.sin(v * np.pi / (s * g.uniform(.4, 1.5))) > g.uniform(-.3, .5)).astype(np.float32)
        img = base + cv2.GaussianBlur(m, (0, 0), g.uniform(.8, 4))[..., None] * (other - base)
    elif kind == 4:  # printed tablecloth or clutter: random coloured shapes
        img = np.broadcast_to(base, (h, w, 3)).copy()
        for _ in range(int(g.integers(3, 26))):
            c = tuple(float(v) for v in base + g.normal(0, 60, 3))
            p = (int(g.integers(0, w)), int(g.integers(0, h)))
            if g.random() < .5:
                cv2.ellipse(img, p, (int(g.integers(10, w // 3)), int(g.integers(8, h // 5))), float(g.integers(0, 180)), 0, 360, c, -1)
            else:
                cv2.line(img, p, (int(g.integers(0, w)), int(g.integers(0, h))), c, int(g.integers(3, 40)))
        img = cv2.GaussianBlur(img, (0, 0), g.uniform(1, 9))
    elif kind == 5:  # basket or wicker: light and dark strands crossing over and under
        s = int(g.integers(14, 60))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        t = g.uniform(0, np.pi)
        u, v = (xx * np.cos(t) + yy * np.sin(t)) / s, (-xx * np.sin(t) + yy * np.cos(t)) / (s * g.uniform(.4, 1))
        over = (np.floor(u) + np.floor(v)) % 2
        strand = np.where(over > 0, np.sin((u % 1) * np.pi), np.sin((v % 1) * np.pi)) ** .6
        pale = (np.floor(u * g.uniform(.3, 1)) + np.floor(v) * int(g.integers(1, 3))) % int(g.integers(2, 4)) == 0
        dark, light = base * g.uniform(.1, .5), np.minimum(base * .4 + g.uniform(110, 160), 255)
        img = np.where(pale[..., None], light, dark) * (.35 + .65 * strand[..., None])
        img = cv2.GaussianBlur(img.astype(np.float32), (0, 0), g.uniform(.6, 3))
    else:            # near-black surface or very soft, out-of-focus room
        img = base * g.uniform(.1, .5) + smooth(g, int(g.integers(2, 6)), h, w, -20, 45)[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)


def crumple(g, doc):
    """bend the sheet: curls, waves and folds, with matching shading. Returns the image and its outline mask."""
    h, w = doc.shape[:2]
    pad = int(.08 * w)
    doc = cv2.copyMakeBorder(doc, pad, pad, pad, pad, cv2.BORDER_REPLICATE)
    mask = np.zeros(doc.shape[:2], np.uint8)
    mask[pad:-pad, pad:-pad] = 255
    H, W = mask.shape
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    amp = g.uniform(.005, .035) * w
    dx = amp * np.sin(yy / H * np.pi * g.uniform(.5, 3) + g.uniform(0, 6)) + smooth(g, 5, H, W, -amp / 2, amp / 2)
    bow = g.uniform(-.045, .045) * w
    dy = bow * ((xx / W - .5) ** 2 * 4) + smooth(g, 5, H, W, -amp / 2, amp / 2)
    doc = cv2.remap(doc, xx + dx, yy + dy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    mask = cv2.remap(mask, xx + dx, yy + dy, cv2.INTER_LINEAR)
    light = 1 + smooth(g, int(g.integers(3, 9)), H, W, -.1, .06)
    for _ in range(int(g.integers(0, 4))):  # fold lines
        t, c = g.uniform(0, np.pi) if g.random() < .4 else np.pi / 2, g.uniform(.15, .85)
        d = (xx - c * W) * np.cos(t) + (yy - c * H) * np.sin(t)
        light += g.uniform(.04, .16) * np.sign(d) * np.exp(-np.abs(d) / (g.uniform(.01, .08) * W))
    return np.clip(doc * light[..., None], 0, 255).astype(np.uint8), mask


def redact(g, img):
    """hide a few areas the way people hide private details; done to every type alike"""
    h, w = img.shape[:2]
    kind = g.integers(0, 3)
    for _ in range(int(g.integers(1, 9))):
        bw, bh = int(w * g.uniform(.1, .5)), int(h * g.uniform(.02, .1))
        x, y = int(g.integers(0, w - bw)), int(g.integers(0, h - bh))
        r, s = img[y:y + bh, x:x + bw], max(4, int(w * g.uniform(.02, .06)))
        if kind == 0:
            small = cv2.resize(r, (max(1, bw // s), max(1, bh // s)), interpolation=cv2.INTER_AREA)
            img[y:y + bh, x:x + bw] = cv2.resize(small, (bw, bh), interpolation=cv2.INTER_NEAREST)
        elif kind == 1:
            img[y:y + bh, x:x + bw] = cv2.GaussianBlur(r, (0, 0), s / 2)
        else:
            r[:] = g.choice([0, 30, 255]) if g.random() < .7 else r.reshape(-1, 3).mean(0)
    return img


def photo(g, doc, size=1000, truth=False, table=background, reach=None):
    """size: longest side of the photo in pixels, 1000 being the scale every measure below was chosen at
    truth: also return where the sheet is (white on black), used to teach the paper finder
    reach: how large the sheet is, 1 being a sheet that just fits the frame. Without it the distance is an ordinary one"""
    z = size / 1000
    if max(doc.shape[:2]) > 1400 * z:
        k = 1400 * z / max(doc.shape[:2])
        doc = cv2.resize(doc, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    if g.random() < .3:  # faded print
        doc = (255 - (255 - doc.astype(np.float32)) * g.uniform(.45, .9)).astype(np.uint8)
    if g.random() < .65:
        doc, mask0 = crumple(g, doc)
    else:
        mask0 = np.full(doc.shape[:2], 255, np.uint8)
    aspect = g.choice([3 / 4, 3 / 4, 2 / 3, 1, 4 / 3, 9 / 16])
    h, w = (1000, int(1000 * aspect)) if aspect <= 1 else (int(1000 / aspect), 1000)
    H, W = round(h * z), round(w * z)
    canvas = cv2.resize(table(g, h, w), (W, H), interpolation=cv2.INTER_LINEAR)
    h, w = doc.shape[:2]
    fit = min(W / w, H / h)
    # from a small sheet on a table to a close-up that runs out of the frame
    s = fit * (g.uniform(*reach) if reach else g.uniform(.55, 1.0) if g.random() < .65 else g.uniform(1.0, 1.35))
    cw, ch = w * s / 2, h * s / 2
    a = np.deg2rad(g.normal(0, 7))
    pts = np.array([[-cw, -ch], [cw, -ch], [cw, ch], [-cw, ch]])
    pts += g.uniform(-.06, .06, (4, 2)) * [2 * cw, 2 * ch]  # uneven corners give perspective
    pts = pts @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + [W / 2 + g.uniform(-.08, .08) * W, H / 2 + g.uniform(-.08, .08) * H]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(pts))
    warped = cv2.warpPerspective(doc, M, (W, H), flags=cv2.INTER_AREA)
    mask = cv2.warpPerspective(mask0, M, (W, H))
    off = round(int(g.integers(3, 14)) * z)
    shadow = cv2.GaussianBlur(np.roll(mask, (off, off), (0, 1)), (0, 0), 8 * z).astype(np.float32)[..., None] / 255
    canvas = (canvas * (1 - .45 * shadow)).astype(np.uint8)
    m = mask[..., None].astype(np.float32) / 255
    img = (warped * m + canvas * (1 - m)).astype(np.float32)
    if g.random() < .15:  # fingertips at the edge
        for _ in range(int(g.integers(1, 4))):
            side = g.integers(0, 3)
            p = (int([0, W, g.integers(0, W)][side]), int(H if side == 2 else g.integers(H // 3, H)))
            lay = np.zeros((H, W), np.uint8)
            cv2.ellipse(lay, p, (int(W * g.uniform(.04, .1)), int(W * g.uniform(.1, .2))), float([90, 90, 0][side] + g.normal(0, 25)), 0, 360, 255, -1)
            lay = cv2.GaussianBlur(lay, (0, 0), 3 * z).astype(np.float32)[..., None] / 255
            img = img * (1 - lay) + np.float32([110, 145, 195]) * g.uniform(.45, 1.15) * lay
    # uneven light, dim rooms and a colour cast
    light = smooth(g, 3, H, W, .62, 1.12) * (g.uniform(.45, .8) if g.random() < .2 else 1)
    img = np.clip(img * light[..., None] * g.uniform(.88, 1.06, 3), 0, 255).astype(np.uint8)
    return (img, mask) if truth else img


def scan(g, doc):
    h, w = doc.shape[:2]
    p = int(max(h, w) * g.uniform(0, .04))
    img = cv2.copyMakeBorder(doc, p, p, p, p, cv2.BORDER_CONSTANT, value=[int(g.integers(225, 256))] * 3)
    M = cv2.getRotationMatrix2D((img.shape[1] / 2, img.shape[0] / 2), g.normal(0, 1.2), 1)
    img = cv2.warpAffine(img, M, img.shape[1::-1], borderValue=(240, 240, 240))
    if g.random() < .45:
        img = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    return np.clip((img.astype(np.float32) - 128) * g.uniform(.85, 1.3) + 128 + g.uniform(-12, 12), 0, 255).astype(np.uint8)


def screen(g, doc):
    """a saved image or screenshot: sometimes cropped, sometimes with bars around it"""
    h, w = doc.shape[:2]
    if g.random() < .35:
        t, b = int(h * g.uniform(0, .12)), int(h * g.uniform(0, .15))
        doc = doc[t:h - b]
    if g.random() < .25:
        t, b, s = (int(max(h, w) * g.uniform(0, m)) for m in (.12, .12, .06))
        doc = cv2.copyMakeBorder(doc, t, b, s, s, cv2.BORDER_CONSTANT, value=[int(g.choice([0, 20, 245, 255]))] * 3)
    return doc.copy()


def partial(g, doc):
    """only part of the page in view, often without its title; done to every type alike"""
    h, w = doc.shape[:2]
    if g.random() < .5:
        return doc[int(h * g.uniform(.12, .35)):].copy()
    kh, kw = g.uniform(.5, .85), g.uniform(.75, 1)
    y, x = int(h * g.uniform(0, 1 - kh)), int(w * g.uniform(0, 1 - kw))
    return doc[y:y + int(h * kh), x:x + int(w * kw)].copy()


@lru_cache(1)
def tells(clean):
    """where words stand that tell the type of each sheet (tells.csv of render.js, from round 10 on)"""
    with open(Path(clean) / "tells.csv") as fh:
        rows = [r.strip().split(",") for r in fh]
    return {r[0]: [tuple(map(int, b.split())) for b in r[1:]] for r in rows}


def close_up(g, doc, words=()):
    """a photo taken too near: one part of the page, often between the title and the foot, sometimes with a strip painted over.
    words: boxes of which at least one must stay whole in the picture; without them any part will do"""
    h, w = doc.shape[:2]
    if words:
        for _ in range(12):
            part, (x, y) = crop_of(g, doc)
            if any(a >= x and c <= x + part.shape[1] and b >= y and d <= y + part.shape[0] for a, b, c, d in words):
                return part
        a, b, c, d = words[g.integers(0, len(words))]  # none fits: a part around one of the words
        high, wide = min(h, max(int(h * .35), d - b + 40)), min(w, max(int(w * .7), c - a + 40))
        y, x = (int(np.clip((p + q - n) / 2, 0, m - n)) for p, q, n, m in ((b, d, high, h), (a, c, wide, w)))
        return doc[y:y + high, x:x + wide].copy()
    return crop_of(g, doc)[0]


def crop_of(g, doc):
    h, w = doc.shape[:2]
    kh, kw = g.uniform(.3, .65), g.uniform(.45, .95)
    high = min(kh * h, kw * w * g.uniform(.9, 1.7))  # a photo is not a narrow slot
    y = g.uniform(.12, .5) * h if g.random() < .7 else g.uniform(0, .12) * h
    y, x = int(min(y, h - high)), int(w * g.uniform(0, 1 - kw))
    part = doc[y:y + int(high), x:x + int(w * kw)].copy()
    if g.random() < .3:  # private lines painted over before sending
        a, b = int(g.uniform(0, .5) * len(part)), int(g.uniform(.05, .2) * len(part))
        part[a:a + b, int(g.uniform(0, .5) * part.shape[1]):] = int(g.choice([0, 30, 120, 255]))
    return part, (x, y)


def smear(g, img):
    """private parts wiped over with a finger in a phone app: soft, round-ended strokes in the colours below them"""
    h, w = img.shape[:2]
    soft = cv2.GaussianBlur(cv2.resize(img, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA), (0, 0), max(2, w * g.uniform(.006, .02)))
    soft = cv2.resize(soft, (w, h), interpolation=cv2.INTER_LINEAR)
    mask = np.zeros((h, w), np.uint8)
    for _ in range(int(g.integers(1, 5))):
        thick, x0, y = int(w * g.uniform(.03, .09)), w * g.uniform(0, .6), h * g.uniform(0, 1)
        x1 = min(w * .98, x0 + w * g.uniform(.12, .6))
        for k in range(int(g.integers(1, 6))):  # one or more strokes below each other
            p = np.stack([np.linspace(x0, x1, 6), y + k * thick * .8 + g.normal(0, thick * .12, 6)], 1).astype(np.int32)
            cv2.polylines(mask, [p], False, 255, thick, cv2.LINE_AA)
    m = cv2.GaussianBlur(mask, (0, 0), max(1, w * .002)).astype(np.float32)[..., None] / 255
    return (soft * m + img * (1 - m)).astype(np.uint8)


SKIN = np.float32([[150, 180, 224], [120, 155, 205], [95, 130, 182], [70, 100, 150], [50, 72, 112]])  # from light to dark


def hand(g, img):
    """fingers that hold the sheet: they reach in from one side of the photo, sometimes with the thumb at another place"""
    h, w = img.shape[:2]
    tone, side = SKIN[g.integers(0, len(SKIN))] * g.uniform(.75, 1.1), int(g.integers(0, 4))  # left, right, bottom, top
    size, at, lean = min(h, w) * g.uniform(.05, .085), g.uniform(.15, .75), g.normal(0, .3)
    nail = tone * .6 + np.float32([190, 190, 215]) * .4 if g.random() < .7 else np.float32(g.uniform(20, 230, 3))
    fingers = [(at + k * size * 2.1 / (h if side < 2 else w), g.uniform(.12, .42)) for k in range(int(g.integers(1, 5)))]
    if g.random() < .5:
        fingers.append((g.uniform(.05, .95), g.uniform(.1, .28)))
    out = img.astype(np.float32)
    for pos, reach in fingers:
        thick, angle = size * g.uniform(.85, 1.2), lean + g.normal(0, .08)
        way = np.array([[np.cos(angle), np.sin(angle)], [-np.cos(angle), np.sin(angle)], [np.sin(angle), -np.cos(angle)], [np.sin(angle), np.cos(angle)]][side])
        start = np.array([[0, pos * h], [w, pos * h], [pos * w, h], [pos * w, 0]][side]) - way * thick * 2
        tip = start + way * (reach * (w if side < 2 else h) + thick * 2)
        lay, shade, top = (np.zeros((h, w), np.uint8) for _ in range(3))
        for t in np.linspace(0, 1, 40):  # a finger is a little thinner at the tip
            p, r = start + (tip - start) * t, thick * (1.12 - .22 * t)
            cv2.circle(lay, tuple(int(v) for v in p), int(r), 255, -1)
            cv2.circle(shade, tuple(int(v) for v in p - np.array([-way[1], way[0]]) * r * .3), max(1, int(r * .55)), 255, -1)
        cv2.ellipse(top, tuple(int(v) for v in tip - way * thick * .15), (int(thick * .6), int(thick * .45)), float(np.degrees(np.arctan2(way[1], way[0]))), 0, 360, 255, -1)
        soft = lambda m, z: cv2.GaussianBlur(m, (0, 0), max(.8, z)).astype(np.float32)[..., None] / 255
        out *= 1 - .4 * soft(np.roll(lay, (int(thick * .3), int(thick * .25)), (0, 1)), thick * .3)  # the shadow on the sheet
        m = soft(lay, thick * .05)
        skin = tone * (.78 + .3 * soft(shade, thick * .35))
        if g.random() < .8:
            n = soft(top, thick * .05)
            skin = skin * (1 - n) + nail * n
        out = out * (1 - m) + skin * m
    return np.clip(out, 0, 255).astype(np.uint8)


def one(job, again=False, doc=None):
    """again: a second, different picture of the same document. doc: use this image in place of the file (see visible.py)"""
    src, dst = job
    seed = zlib.crc32("/".join(Path(src).parts[-3:]).encode())
    g, own = (np.random.default_rng((seed, 2)), np.random.default_rng((seed, 3))) if again else (np.random.default_rng(seed), np.random.default_rng((seed, 1)))
    doc = cv2.imread(src) if doc is None else doc
    if Path(src).name.startswith(("r4_", "r5_", "r6_", "r7_")) and g.random() < .15:
        doc = partial(g, doc)
    far, near = False, False
    if Path(src).name.startswith("r9_"):  # round 9: people hold the phone too near or too far. The share is the same for every type
        near, far = (p := g.random()) < .45, p > .72
        if near:
            doc = close_up(g, doc)
    ten = Path(src).name.startswith("r10_")
    if ten:  # round 10. Only invoices, receipts and tax invoices have many new sheets, so the other types get more close photos, hands and smears:
        # over the whole training set each of these then says little about the type. In the images for measuring the shares are equal
        split, label = Path(src).parts[-3:-1]
        many = split == "train" and label in ("invoice", "receipt", "tax_invoice", "other")
        close = .5 if many else .95 if split == "train" else .55
        near, far = (p := g.random()) < close, p > (.97 if split == "train" else .85)
        touch = .2 if many else .85 if split == "train" else .4
        if near:
            doc = close_up(g, doc, tells(Path(src).parents[2]).get("/".join(Path(src).parts[-3:]), ()))
        if g.random() < touch * .65:
            doc = smear(g, doc)
    eleven = Path(src).name.startswith("r11_")
    if eleven:  # round 11: most sheets at the usual distance, with the same shares for every type
        near, far = (p := g.random()) < .3, p > .9
        touch = .2
        if near:
            doc = close_up(g, doc, tells(Path(src).parents[2]).get("/".join(Path(src).parts[-3:]), ()))
        if g.random() < touch * .65:
            doc = smear(g, doc)
    distance = "far" if far else "near" if near else ""
    reach = (.18, .5) if far else (.95, 1.5) if near else None
    # what people send runs from a small saved picture to a sharp phone photo
    size = round(own.uniform(640, 1000) if own.random() < .25 else own.uniform(1000, 1600))
    kind = str(g.choice(["screen", "scan", "photo"], p=[.15, .1, .75] if again else [.3, .15, .55]))
    if far:
        kind, size = "photo", round(own.uniform(1900, 3200))  # a phone photo in full size, or nothing on the sheet could be read
        if g.random() < .35:  # people cover lines of the sheet, not of the table around it
            doc = redact(g, doc)
    img = {"screen": lambda: screen(g, doc), "scan": lambda: scan(g, doc), "photo": lambda: photo(g, doc, size, reach=reach)}[kind]()
    k = size / max(img.shape[:2])
    if k < 1:
        img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    if (ten or eleven) and kind == "photo" and not far and g.random() < touch:
        img = hand(g, img)
    if not far and g.random() < (.15 if ten or eleven else .35):
        img = redact(g, img)
    if kind != "screen":
        if g.random() < .4:
            img = cv2.GaussianBlur(img, (0, 0), g.uniform(.3, 1.6))
        img = np.clip(img + g.normal(0, g.uniform(1, 9), img.shape), 0, 255).astype(np.uint8)
    if dst is None:
        return img, kind, distance
    cv2.imwrite(dst, img, [cv2.IMWRITE_JPEG_QUALITY, int(g.integers(60, 93))])
    return kind, distance


def main(clean, out, again=False):
    clean, out = Path(clean), Path(out)
    files = sorted(clean.glob("train/*/*.jpg" if again else "*/*/*.jpg"))
    jobs = []
    for f in files:
        d = out / f.relative_to(clean)
        d.parent.mkdir(parents=True, exist_ok=True)
        jobs.append((str(f), str(d)))
    with Pool() as p:
        looks = p.map(with_options(one, again=again), jobs, chunksize=16)
    with open(out / "labels.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["file", "split", "label", "layout", "look", "distance"])
        for (_, d), look in zip(jobs, looks):
            r = Path(d).relative_to(out)
            wr.writerow([r.as_posix(), r.parts[0], r.parts[1], r.stem.split("_L")[1], *look])
    print(len(jobs), "images")


if __name__ == "__main__":
    main(*sys.argv[1:3], again="--again" in sys.argv)
