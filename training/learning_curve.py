"""วัดผลโมเดลที่เทรนด้วยภาพบางส่วน แล้วเขียน learning_curve.csv
ใช้: python learning_curve.py <โฟลเดอร์ financial-documents> <ไฟล์ผลลัพธ์ .csv> 25=<โฟลเดอร์โมเดล> 50=<โฟลเดอร์โมเดล> 100=<โฟลเดอร์โมเดล>
โมเดลแต่ละชุดมาจาก train_classic.py และ train_vit.py ของรุ่นที่ 3 (คอมมิต 86857d0) ที่ใส่ --share .25 หรือ --share .5"""
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from common import CLASSES, read_rows
from predict import MODELS, Classifier

SPLITS = ("train", "test", "test_unseen_layout")
_loaded = {}


def answer(file, data, folders):
    cv2.setNumThreads(1)
    if not _loaded:
        _loaded.update({(f, m): Classifier(f, m) for f in folders for m in MODELS})
    ready = next(iter(_loaded.values())).prepare(Image.open(Path(data) / file).convert("RGB"))
    return [int(k.answer(*ready).argmax()) for k in _loaded.values()]


def main(data, out, *pairs):
    shares, folders = zip(*(p.split("=", 1) for p in pairs))
    table = []
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        for split in SPLITS:
            rows = read_rows(data, split)
            if split == "train":  # วัดเฉพาะภาพที่ทุกขนาดได้เรียนเหมือนกัน (ชุด 25%) จำนวน 1,000 ภาพ
                from train_vit import subset
                rows = [rows[i] for i in subset(np.array([CLASSES.index(r["label"]) for r in rows]), min(map(float, shares)) / 100)[::3]]
            truth = np.array([CLASSES.index(r["label"]) for r in rows])
            got = np.array(list(pool.map(partial(answer, data=data, folders=folders), [r["file"] for r in rows], chunksize=16)))
            names = [(s, m) for s in shares for m in MODELS]
            table += [[m, s, split, round(float((got[:, i] == truth).mean()), 4)] for i, (s, m) in enumerate(names)]
            print(*table[-len(names):], sep="\n", flush=True)
    with open(out, "w", newline="") as fh:
        csv.writer(fh).writerows([["model", "train_share_percent", "split", "accuracy"], *table])


if __name__ == "__main__":
    main(*sys.argv[1:])
