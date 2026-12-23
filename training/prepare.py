"""เตรียมภาพทั้งชุดครั้งเดียวแล้วเก็บไว้ ทั้ง 3 โมเดลจะได้เรียนจากภาพเดียวกัน
ใช้: python prepare.py <โฟลเดอร์ financial-documents> <โฟลเดอร์เก็บผล>"""
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import cv2
import numpy as np

from augment import augment
from common import CLASSES, letterbox, read_rows
from hog_features import HOG_CONFIG, features
from lines import text_lines
from paper import straighten
from pipeline import page, shrink


def one(job, data, train):
    i, file = job
    cv2.setNumThreads(1)
    full = shrink(cv2.imread(str(Path(data) / file)))
    paper = straighten(full)
    big, wide = (letterbox(v, HOG_CONFIG["size"]) for v in (paper, full))
    if train:  # ภาพเดิม ภาพกระดาษที่สุ่มปรับ และภาพเต็มที่สุ่มปรับ
        views = [big, augment(big, (0, i)), augment(wide, (1, i))]
    else:
        views = [big, wide]
    hogs = [features(v, **HOG_CONFIG) for v in views]
    return page(full), page(paper), text_lines(paper), np.stack(hogs)


def main(data, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for split in ("val", "train"):
        rows = read_rows(data, split)
        arrays = {}
        with ProcessPoolExecutor() as pool:
            job = partial(one, data=data, train=split == "train")
            for i, res in enumerate(pool.map(job, enumerate(r["file"] for r in rows), chunksize=32)):
                for name, a in zip(("full", "paper", "lines", "hog"), res):
                    if i == 0:
                        arrays[name] = np.lib.format.open_memmap(out / f"{split}_{name}.npy", "w+", a.dtype, (len(rows), *a.shape))
                    arrays[name][i] = a
        for a in arrays.values():
            a.flush()
        np.save(out / f"{split}_y.npy", np.array([CLASSES.index(r["label"]) for r in rows]))
        print(split, len(rows), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:3])
