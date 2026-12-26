"""Finds the test images on which the title of the document cannot be read, because it was cut off, covered or came out tiny.
usage: python visible.py <cleanDir> <outDir>   (after describe.js; adds the column "title" to <outDir>/info.csv)
Each picture is made again with parts of the title inverted. The parts that still change the result are the parts that can be seen.
The column says seen, hidden, or none for a document that has no title, such as a cheque or a passbook page."""
import csv, sys
from functools import partial
from multiprocessing import Pool
from pathlib import Path
import cv2
import numpy as np
import effects

CELLS = [(row, col) for row in range(2) for col in range(3)]
ENOUGH, SMALLEST = .7, 9  # share of the title in view, and its height in pixels


def cover(g, img):
    """effects.redact, but blurred and pixelated areas become black: nobody can read them either"""
    h, w = img.shape[:2]
    kind = g.integers(0, 3)
    for _ in range(int(g.integers(1, 9))):
        bw, bh = int(w * g.uniform(.1, .5)), int(h * g.uniform(.02, .1))
        x, y = int(g.integers(0, w - bw)), int(g.integers(0, h - bh))
        g.uniform(.02, .06)
        if kind == 2 and g.random() < .7:
            g.choice([0, 30, 255])
        img[y:y + bh, x:x + bw] = 0
    return img


def look(row, clean):
    file, *box = row
    if not box:
        return file, "none"
    effects.redact = cover
    cv2.setNumThreads(1)
    src = str(Path(clean) / file)
    doc, (x0, y0, x1, y1) = cv2.imread(src), map(int, box)
    xs, ys = np.linspace(x0, x1, 4).round().astype(int), np.linspace(y0, y1, 3).round().astype(int)
    draw = lambda image: effects.one((src, None), doc=image)[0].astype(np.int16)
    plain, changed = draw(doc.copy()), []
    for bit in (1, 2, 4):  # three pictures are enough to tell six parts from each other
        d = doc.copy()
        for n, (i, j) in enumerate(CELLS, 1):
            if n & bit:
                d[ys[i]:ys[i + 1], xs[j]:xs[j + 1]] ^= 255
        changed.append(np.abs(draw(d) - plain).max(2) > 25)
    code = sum(c.astype(np.uint8) * b for c, b in zip(changed, (1, 2, 4)))
    code = cv2.medianBlur(code, 3)
    area = np.array([(code == n).sum() for n in range(1, 7)])
    if area.max() < 20:
        return file, "hidden"
    rows = np.flatnonzero((code == 1 + area.argmax()).any(1))
    return file, "seen" if np.minimum(area / area.max(), 1).mean() >= ENOUGH and 2 * (np.ptp(rows) + 1) >= SMALLEST else "hidden"


def main(clean, out):
    with open(Path(clean) / "title_boxes.csv", newline="") as fh:
        rows = [r for r in csv.reader(fh) if not r[0].startswith("train/")]
    with Pool() as p:
        title = dict(p.map(partial(look, clean=clean), rows, chunksize=16))
    file = Path(out) / "info.csv"
    with open(file, newline="") as fh:
        info = {r["file"]: r for r in csv.DictReader(fh)}
    for f in title:
        info.setdefault(f, {"file": f, "language": "", "marked": ""})["title"] = title[f]
    with open(file, "w", newline="") as fh:
        wr = csv.DictWriter(fh, ["file", "language", "marked", "title"])
        wr.writeheader()
        wr.writerows(info.values())
    print({k: list(title.values()).count(k) for k in ("seen", "hidden", "none")})


if __name__ == "__main__":
    main(*sys.argv[1:3])
