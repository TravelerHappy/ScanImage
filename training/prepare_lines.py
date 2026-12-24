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
from lines import cut, find_lines
from paper import straighten
from pipeline import shrink

TITLES = ["invoice", "tax_invoice", "bank_statement", "credit_card_statement", "payslip", "receipt", "transfer_slip", "withholding_tax", "other"]


def titled(job):
    """หัวกระดาษที่สร้างเอง: ทำให้เหมือนภาพถ่าย แล้วดูว่าบรรทัดไหนทับกับตำแหน่งชื่อเอกสารจริง"""
    seed, path, label, box = job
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
    x0, y0, x1, y1 = box
    ink, boxes, to_strip = find_lines(img)
    c = to_strip[:, :2] @ (m[:, :2] @ np.array([[x0, x1, x0, x1], [y0, y0, y1, y1]]) + m[:, 2:]) + to_strip[:, 2:]
    tx0, ty0, tx1, ty1 = *c.min(1), *c.max(1)
    res = []
    for b in boxes:
        ix = max(0, min(b[2], tx1) - max(b[0], tx0)) / (b[2] - b[0])
        iy = max(0, min(b[3], ty1) - max(b[1], ty0)) / (b[3] - b[1])
        starts = abs(b[0] - tx0) < .12 * (tx1 - tx0)  # ต้องเห็นคำแรกของชื่อเอกสาร
        if ix > .8 and iy > .7 and starts:
            res.append((cut(ink, b), 1 + TITLES.index(label) if label in TITLES else 0))
        elif ix * iy < .1:
            res.append((cut(ink, b), 0))
    return res


def untitled(path):
    """เอกสารประเภทที่ไม่อยู่ใน TITLES ทุกบรรทัดจึงตอบว่าไม่ใช่"""
    cv2.setNumThreads(1)
    ink, boxes, _ = find_lines(straighten(shrink(cv2.imread(path))))
    return [(cut(ink, b), 0) for b in boxes]


def main(titles, data, out):
    with open(Path(titles) / "titles.csv", newline="") as fh:
        rows = list(csv.DictReader(fh))
    jobs = [(i, str(Path(titles) / r["file"]), r["label"], [int(r[k]) for k in ("x0", "y0", "x1", "y1")]) for i, r in enumerate(rows)]
    np.random.default_rng(0).shuffle(jobs := np.array(jobs, dtype=object))
    other = [str(Path(data) / r["file"]) for r in read_rows(data, "train") if r["label"] not in TITLES][::2]
    with ProcessPoolExecutor() as pool:
        found = [v for res in pool.map(titled, jobs, chunksize=64) for v in res]
        extra = [v for res in pool.map(untitled, other, chunksize=16) for v in res]
    n = len(found) - len(found) // 12  # ท้ายชุดเก็บไว้วัดผล
    x, y = np.stack([v[0] for v in found[:n] + extra + found[n:]]), np.array([v[1] for v in found[:n] + extra + found[n:]])
    np.savez(Path(out) / "lines.npz", x=x, y=y, train=n + len(extra))
    print("lines", len(y), "titles found", f"{(y > 0).sum() / len(rows):.2f}", np.bincount(y))


if __name__ == "__main__":
    main(*sys.argv[1:4])
