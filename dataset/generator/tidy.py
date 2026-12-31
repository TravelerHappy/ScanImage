"""Round 11 cleaned up the older images. usage: python tidy.py <cleanDir> <outDir>   (last of all steps, after visible.py)
1. Near photos of round 9 in train and val on which no word is left that tells the type are taken out: nobody could answer them, and they teach guessing.
2. The images "check" of rounds 9 and 10 were measured once and are used up. They become validation images: their layouts are not in the training set,
   so choosing settings on them shows what happens with sheets the models have never seen."""
import csv, sys, zlib
from functools import partial
from multiprocessing import Pool
from pathlib import Path
import cv2
import numpy as np
import effects


def readable(file, clean, words):
    """replays the first steps of effects.one: was this photo taken too near, and is at least one telling word (nearly) whole in it?"""
    src = Path(clean) / file
    g = np.random.default_rng(zlib.crc32("/".join(src.parts[-3:]).encode()))
    if not g.random() < .45:
        return True
    part, (x, y) = effects.crop_of(g, cv2.imread(str(src)))
    h, w = part.shape[:2]
    return any(min(c, x + w) - max(a, x) >= .75 * (c - a) and min(d, y + h) - max(b, y) >= .8 * (d - b) for a, b, c, d in words.get(file, ()))


def main(clean, out):
    out = Path(out)
    with open(out / "labels.csv", newline="") as fh:
        rows = list(csv.DictReader(fh))
    ask = [r["file"] for r in rows if "/r9_" in r["file"] and r["split"] in ("train", "val") and r["label"] != "other"]
    with Pool() as p:
        ok = p.map(partial(readable, clean=clean, words=effects.tells(clean)), ask, chunksize=16)
    drop = {f for f, k in zip(ask, ok) if not k}
    for f in drop:
        (out / f).unlink(missing_ok=True)
    rows, moved = [r for r in rows if r["file"] not in drop], 0
    used = lambda f: f.startswith("check/") and ("/r9_" in f or "/r10_" in f)
    for r in rows:
        if used(r["file"]):
            new = "val" + r["file"][5:]
            (out / r["file"]).rename(out / new)
            r["file"], r["split"], moved = new, "val", moved + 1
    with open(out / "labels.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, rows[0].keys())
        wr.writeheader()
        wr.writerows(rows)
    for name in ("kinds.csv", "groups.csv", "info.csv"):
        lines = (out / name).read_text().splitlines()
        (out / name).write_text("\n".join("val" + v[5:] if used(v) else v for v in lines) + "\n")
    print(len(drop), "near photos without a telling word taken out,", moved, "check images moved to val")


if __name__ == "__main__":
    main(*sys.argv[1:3])
