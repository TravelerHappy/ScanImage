"""Step 2: make clean documents look like screenshots, scans or phone photos.
usage: python effects.py <cleanDir> <outDir>
The effect mix is the same for every type, so no type can be recognised by its background or lighting."""
import csv, sys, zlib
from multiprocessing import Pool
from pathlib import Path
import cv2
import numpy as np

SIZE = 512  # longest side of the final image


def background(g, h, w):
    base = (g.integers(45, 220) + g.normal(0, 16, 3)).astype(np.float32)  # mostly muted, like real desks
    kind = g.integers(0, 3)
    if kind == 0:    # plain desk with a soft gradient
        ramp = np.linspace(-25, 25, w, dtype=np.float32)[None, :, None]
        img = np.broadcast_to(base + ramp, (h, w, 3)).copy()
    elif kind == 1:  # wood-like streaks
        streak = cv2.GaussianBlur(g.normal(0, 30, (h, 1)).astype(np.float32), (1, 9), 0)
        img = base + np.broadcast_to(streak[:, :, None], (h, w, 3)) + cv2.resize(g.normal(0, 9, (h // 4, 6)).astype(np.float32), (w, h))[..., None]
        if g.random() < .5:
            img = cv2.resize(cv2.rotate(img, cv2.ROTATE_90_CLOCKWISE), (w, h))
    else:            # cloth or stone blotches
        img = base + cv2.resize(g.normal(0, 18, (int(g.integers(5, 40)), int(g.integers(5, 40)))).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)


def photo(g, doc):
    aspect = g.choice([3 / 4, 1, 4 / 3, 9 / 16])
    H, W = (1000, int(1000 * aspect)) if aspect <= 1 else (int(1000 / aspect), 1000)
    canvas = background(g, H, W)
    h, w = doc.shape[:2]
    s = min(W / w, H / h) * g.uniform(.72, 1.0)
    cw, ch = w * s / 2, h * s / 2
    a = np.deg2rad(g.normal(0, 6))
    pts = np.array([[-cw, -ch], [cw, -ch], [cw, ch], [-cw, ch]])
    pts += g.uniform(-.05, .05, (4, 2)) * [2 * cw, 2 * ch]  # uneven corners give perspective
    pts = pts @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + [W / 2 + g.uniform(-.04, .04) * W, H / 2 + g.uniform(-.04, .04) * H]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32(pts))
    warped = cv2.warpPerspective(doc, M, (W, H), flags=cv2.INTER_AREA)
    mask = cv2.warpPerspective(np.full((h, w), 255, np.uint8), M, (W, H))
    off = int(g.integers(3, 14))
    shadow = cv2.GaussianBlur(np.roll(mask, (off, off), (0, 1)), (0, 0), 8).astype(np.float32)[..., None] / 255
    canvas = (canvas * (1 - .45 * shadow)).astype(np.uint8)
    m = mask[..., None].astype(np.float32) / 255
    img = (warped * m + canvas * (1 - m))
    # uneven light and a slight colour cast
    light = cv2.resize(g.uniform(.68, 1.12, (3, 3)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    img = img * light[..., None] * g.uniform(.94, 1.05, 3)
    return np.clip(img, 0, 255).astype(np.uint8)


def scan(g, doc):
    h, w = doc.shape[:2]
    p = int(max(h, w) * g.uniform(0, .04))
    img = cv2.copyMakeBorder(doc, p, p, p, p, cv2.BORDER_CONSTANT, value=[int(g.integers(225, 256))] * 3)
    M = cv2.getRotationMatrix2D((img.shape[1] / 2, img.shape[0] / 2), g.normal(0, 1.2), 1)
    img = cv2.warpAffine(img, M, img.shape[1::-1], borderValue=(240, 240, 240))
    if g.random() < .45:
        img = cv2.cvtColor(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), cv2.COLOR_GRAY2BGR)
    return np.clip((img.astype(np.float32) - 128) * g.uniform(.85, 1.3) + 128 + g.uniform(-12, 12), 0, 255).astype(np.uint8)


def one(job):
    src, dst = job
    g = np.random.default_rng(zlib.crc32("/".join(Path(src).parts[-3:]).encode()))
    doc = cv2.imread(src)
    kind = str(g.choice(["screen", "scan", "photo"], p=[.15, .25, .6]))
    img = {"screen": lambda: doc, "scan": lambda: scan(g, doc), "photo": lambda: photo(g, doc)}[kind]()
    k = SIZE / max(img.shape[:2])
    img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    if kind != "screen":
        if g.random() < .4:
            img = cv2.GaussianBlur(img, (0, 0), g.uniform(.3, 1.1))
        img = np.clip(img + g.normal(0, g.uniform(1, 7), img.shape), 0, 255).astype(np.uint8)
    cv2.imwrite(dst, img, [cv2.IMWRITE_JPEG_QUALITY, int(g.integers(60, 93))])
    return kind


def main(clean, out):
    clean, out = Path(clean), Path(out)
    files = sorted(clean.glob("*/*/*.jpg"))
    jobs = []
    for f in files:
        d = out / f.relative_to(clean)
        d.parent.mkdir(parents=True, exist_ok=True)
        jobs.append((str(f), str(d)))
    with Pool() as p:
        kinds = p.map(one, jobs, chunksize=16)
    with open(out / "labels.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["file", "split", "label", "layout", "look"])
        for (_, d), kind in zip(jobs, kinds):
            r = Path(d).relative_to(out)
            wr.writerow([r.as_posix(), r.parts[0], r.parts[1], r.stem.split("_L")[1], kind])
    print(len(jobs), "images")


if __name__ == "__main__":
    main(*sys.argv[1:3])
