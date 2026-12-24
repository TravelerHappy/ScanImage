"""เตรียมบรรทัดตัวหนังสือพร้อมคำตอบ ไว้ฝึกให้โมเดลอ่านชื่อเอกสาร
ใช้: python prepare_lines.py <โฟลเดอร์จาก titles.js> <โฟลเดอร์ financial-documents> <โฟลเดอร์เก็บผล>
คำตอบ 0 คือไม่ใช่ชื่อเอกสาร (ชื่อบริษัท ที่อยู่ ตัวเลข) คำตอบ 1 ขึ้นไปคือประเภทเอกสารตาม TITLES โดย other คือชื่อของเอกสารที่อยู่นอก 10 ประเภท"""
import csv
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np

from common import read_rows
from lines import cut, find_lines, too_long
from paper import straighten
from pipeline import shrink

TITLES = ["invoice", "tax_invoice", "bank_statement", "credit_card_statement", "payslip", "receipt", "transfer_slip", "withholding_tax", "other"]


def titled(job):
    """หัวกระดาษที่สร้างเอง: ทำให้เหมือนภาพถ่าย แล้วดูว่าบรรทัดไหนทับกับตำแหน่งชื่อเอกสารจริง
    titles คือ [(กรอบ, คำตอบเมื่อเห็นช่วงต้นบรรทัด, คำตอบเมื่อเห็นทั้งบรรทัด), ...] คำตอบว่างคืออ่านไม่ครบคำ จึงไม่ใช้"""
    seed, path, titles = job
    cv2.setNumThreads(1)
    g = np.random.default_rng(seed)
    img = cv2.imread(path)
    h, w = img.shape[:2]
    k = g.uniform(420, 768) / w
    m = cv2.getRotationMatrix2D((w / 2, h / 2), g.normal(0, 1.2), k)
    m[:, 2] += (np.array([w, h]) * k - [w, h]) / 2 + g.uniform(-12, 12, 2)
    img = cv2.warpAffine(img, m, (round(w * k), round(h * k)), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    if g.random() < .5:
        img = cv2.GaussianBlur(img, (0, 0), g.uniform(.4, 1.6))
    img = np.clip((img.astype(np.float32) - 255) * g.uniform(.5, 1) + g.uniform(170, 255) + g.normal(0, g.uniform(0, 7), img.shape), 0, 255).astype(np.uint8)
    img = cv2.imdecode(cv2.imencode(".jpg", img, [1, int(g.integers(45, 95))])[1], 1)
    ink, boxes, to_strip = find_lines(img)
    where = []
    for (x0, y0, x1, y1), start, whole in titles:
        c = to_strip[:, :2] @ (m[:, :2] @ np.array([[x0, x1, x0, x1], [y0, y0, y1, y1]]) + m[:, 2:]) + to_strip[:, 2:]
        where.append(((*c.min(1), *c.max(1)), start, whole))
    res = []
    for b in boxes:
        hit, near = None, False
        for t, start, whole in where:
            ix = max(0, min(b[2], t[2]) - max(b[0], t[0])) / (b[2] - b[0])
            iy = max(0, min(b[3], t[3]) - max(b[1], t[1])) / (b[3] - b[1])
            near |= ix * iy >= .1
            if ix > .8 and iy > .7 and abs(b[0] - t[0]) < .12 * (t[2] - t[0]):  # ต้องเห็นคำแรกของชื่อเอกสาร
                hit = start, whole
        if hit and hit[0]:
            res.append((cut(ink, b), 1 + TITLES.index(hit[0] if too_long(b) else hit[1])))
            if too_long(b):
                res.append((cut(ink, b, whole=True), 1 + TITLES.index(hit[1])))
        elif not near:
            res.append((cut(ink, b), 0))
            if too_long(b) and g.random() < .5:
                res.append((cut(ink, b, whole=True), 0))
    return res


def untitled(path):
    """เอกสารประเภทที่ไม่อยู่ใน TITLES ทุกบรรทัดจึงตอบว่าไม่ใช่"""
    cv2.setNumThreads(1)
    ink, boxes, _ = find_lines(straighten(shrink(cv2.imread(path))))
    return [(cut(ink, b), 0) for b in boxes] + [(cut(ink, b, whole=True), 0) for b in boxes[:3] if too_long(b)]


def main(titles, data, out):
    with open(Path(titles) / "titles.csv", newline="") as fh:
        rows = list(csv.DictReader(fh))
    files = {}
    for r in rows:
        files.setdefault(r["file"], []).append(([int(r[k]) for k in ("x0", "y0", "x1", "y1")], r["label"], r["whole"]))
    jobs = [(i, str(Path(titles) / f), t) for i, (f, t) in enumerate(files.items())]
    np.random.default_rng(0).shuffle(jobs := np.array(jobs, dtype=object))
    other = [str(Path(data) / r["file"]) for r in read_rows(data, "train") if r["label"] not in TITLES][::2]
    with ProcessPoolExecutor() as pool:
        found = [v for res in pool.map(titled, jobs, chunksize=64) for v in res]
        extra = [v for res in pool.map(untitled, other, chunksize=16) for v in res]
    n = len(found) - len(found) // 12  # ท้ายชุดเก็บไว้วัดผล
    x, y = np.stack([v[0] for v in found[:n] + extra + found[n:]]), np.array([v[1] for v in found[:n] + extra + found[n:]])
    np.savez(Path(out) / "lines.npz", x=x, y=y, train=n + len(extra))
    print("lines", len(y), "titles found", f"{(y > 0).sum() / len(files):.2f}", np.bincount(y))


if __name__ == "__main__":
    main(*sys.argv[1:4])
