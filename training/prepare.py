"""เตรียมภาพทั้งชุดครั้งเดียวแล้วเก็บไว้ ทุกโมเดลจะได้เรียนจากภาพเดียวกัน
ใช้: python prepare.py <โฟลเดอร์ financial-documents> <โฟลเดอร์เก็บผล> [โฟลเดอร์จาก effects.py --again]
ถ้ามีโฟลเดอร์สุดท้าย ภาพเล็กของชุดเทรนจะมาจากภาพถ่ายอีกแบบของเอกสารเดียวกัน โมเดลจะได้เห็นเอกสารเดียวกันในแสงและมุมที่ต่างกัน"""
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

import cv2
import numpy as np

from augment import augment
from common import CLASSES, Pages, letterbox, read_rows
from hog_features import HOG_CONFIG, features
from lines import text_lines
from paper import Paper
from pipeline import page, shrink, zoom


SMALL = (560, 800)  # ด้านยาวของภาพเล็ก (พิกเซล) เหมือนภาพที่ถูกย่อตอนส่งผ่านแชท


finder = None  # โหลดครั้งเดียวต่อหนึ่ง process


def smaller(img, seed):
    """ย่อภาพ เติมจุดรบกวน แล้วบีบอัดซ้ำ ให้เหมือนภาพความละเอียดต่ำ"""
    g = np.random.default_rng((2, seed))
    k = min(1, g.uniform(*SMALL) / max(img.shape[:2]))
    img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    img = np.clip(img + g.normal(0, g.uniform(0, 7), img.shape), 0, 255).astype(np.uint8)
    return cv2.imdecode(cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, int(g.integers(55, 93))])[1], 1)


def one(job, data, train, small):
    i, file = job
    global finder
    cv2.setNumThreads(1)
    finder = finder or Paper()
    img = cv2.imread(str(Path(data) / file))
    full = shrink(zoom(smaller(img, i) if small else img, finder))
    paper = finder.straighten(full)
    big, wide = (letterbox(v, HOG_CONFIG["size"]) for v in (paper, full))
    if not train:
        views = [big, wide]
    elif small:
        views = [big]
    else:  # ภาพเดิม ภาพกระดาษที่สุ่มปรับ และภาพเต็มที่สุ่มปรับ
        views = [big, augment(big, (0, i)), augment(wide, (1, i))]
    hogs = [features(v, **HOG_CONFIG) for v in views]
    keep = Pages.pack if train else np.asarray
    return keep(page(full)), keep(page(paper)), text_lines(paper), np.stack(hogs)


def main(data, out, again=None):
    """ทุกภาพถูกเตรียมสองครั้ง คือขนาดเดิม และแบบภาพเล็ก (ชื่อไฟล์มี small)"""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for split in ("val", "train"):
        rows = read_rows(data, split)
        for size in ("", "small_"):
            if (out / f"{split}_{size}done").exists():
                continue
            arrays, packed = {}, {"full": [], "paper": []}
            with ProcessPoolExecutor() as pool:
                job = partial(one, data=again if again and size and split == "train" else data, train=split == "train", small=bool(size))
                for i, res in enumerate(pool.map(job, enumerate(r["file"] for r in rows), chunksize=32)):
                    for name, a in zip(("full", "paper", "lines", "hog"), res):
                        if split == "train" and name in packed:
                            packed[name].append(a)
                            continue
                        if i == 0:
                            arrays[name] = np.lib.format.open_memmap(out / f"{split}_{size}{name}.npy", "w+", a.dtype, (len(rows), *a.shape))
                        arrays[name][i] = a
            for a in arrays.values():
                a.flush()
            for name, a in packed.items():
                if a:
                    Pages.save(out / f"{split}_{size}{name}", a)
            (out / f"{split}_{size}done").touch()
            print(split, size, len(rows), flush=True)
        np.save(out / f"{split}_y.npy", np.array([CLASSES.index(r["label"]) for r in rows]))


if __name__ == "__main__":
    main(*sys.argv[1:4])
