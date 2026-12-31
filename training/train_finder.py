"""เทรนตัวหากระดาษจากศูนย์ ใช้เอกสารสังเคราะห์ที่ยังไม่ใส่เอฟเฟกต์ วางบนพื้นหลังสุ่ม จึงรู้ตำแหน่งกระดาษจริงทุกจุดโดยไม่ต้องติดป้ายเอง
ใช้: python train_finder.py <โฟลเดอร์ clean จาก render.js> <โฟลเดอร์เก็บภาพที่เตรียม> <โฟลเดอร์เก็บโมเดล> [จำนวนรอบ] [finder.pt ที่จะเรียนต่อ]"""
import math
import sys
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import torch
from torch.nn import functional as F

sys.path.insert(0, str(Path(__file__).parents[1] / "dataset" / "generator"))
import effects
from finder import SIZE, Finder

REACH = [None, (.15, .55), (1.2, 1.8)], [.5, .38, .12]  # ระยะถ่าย: ปกติ ไกล ใกล้ และสัดส่วนของแต่ละแบบ
VIEWS = 3  # ภาพถ่ายต่อเอกสารหนึ่งใบ


def table(other):
    """พื้นหลังแบบเดียวกับชุดภาพหลัก บางครั้งมีของวางอยู่ด้วย คือกระดาษแผ่นอื่นหรือคีย์บอร์ด"""
    def draw(g, h, w):
        img, extra = effects.background(g, h, w), g.random()
        if extra < .2:  # กระดาษแผ่นอื่นโผล่มาจากขอบภาพ
            k = g.uniform(.5, 1.1) * w / other.shape[1]
            a, (cx, cy) = g.uniform(0, 360), [(0, g.uniform(0, h)), (w, g.uniform(0, h)), (g.uniform(0, w), 0), (g.uniform(0, w), h)][g.integers(0, 4)]
            M = cv2.getRotationMatrix2D((other.shape[1] / 2, other.shape[0] / 2), a, k)
            M[:, 2] += [cx - other.shape[1] / 2, cy - other.shape[0] / 2]
            on = cv2.warpAffine(np.full(other.shape[:2], 255, np.uint8), M, (w, h))[..., None] > 127
            img = np.where(on, (cv2.warpAffine(other, M, (w, h)) * g.uniform(.6, 1)).astype(np.uint8), img)
        elif extra < .28:  # คีย์บอร์ด
            s, c = int(g.integers(40, 90)), tuple(float(v) for v in g.integers(10, 235) + g.normal(0, 6, 3))
            for y in range(0, h, s):
                for x in range(-int(g.integers(0, s)), w, s):
                    cv2.rectangle(img, (x + s // 10, y + s // 10), (x + s - s // 10, y + s - s // 10), c, -1)
        return img
    return draw


def one(job):
    """คืน (ภาพ, กระดาษอยู่ตรงไหน) ขนาด 192 x 192"""
    src, other, view = job
    cv2.setNumThreads(1)
    g = np.random.default_rng((zlib.crc32("/".join(Path(src).parts[-3:]).encode()), view, 6))
    doc = cv2.imread(src)
    if g.random() < .15:
        doc = effects.partial(g, doc)
    kind = g.random()
    if kind < .84:
        img, mask = effects.photo(g, doc, int(g.integers(400, 700)), True, table(cv2.imread(other)), REACH[0][g.choice(3, p=REACH[1])])
    else:  # ไฟล์และภาพสแกน กระดาษเต็มภาพอยู่แล้ว
        img = effects.scan(g, doc) if kind < .92 else effects.screen(g, doc)
        mask = np.full(img.shape[:2], 255, np.uint8)
    if g.random() < .3:
        img = effects.redact(g, img)
    img, mask = (cv2.resize(v, (SIZE, SIZE), interpolation=cv2.INTER_AREA) for v in (img, mask))
    return np.clip(img + g.normal(0, g.uniform(0, 5), img.shape), 0, 255).astype(np.uint8), mask


def sheets(clean, prep):
    file = Path(prep) / "sheets.npz"
    if not file.exists():
        files = sorted(map(str, Path(clean).glob("train/*/*.jpg")))
        mixed = np.random.default_rng(0).permutation(len(files))
        jobs = [(f, files[mixed[(i + v) % len(files)]], v) for v in range(VIEWS) for i, f in enumerate(files)]
        with ProcessPoolExecutor() as pool:
            x, y = zip(*pool.map(one, jobs, chunksize=32))
        np.savez(file, x=np.stack(x), y=np.stack(y))
    d = np.load(file)
    return torch.from_numpy(d["x"]), torch.from_numpy(d["y"])


def vary(x, y, g):
    """กลับด้าน หมุน ขยายบางส่วน และเปลี่ยนสี ให้แต่ละรอบเห็นภาพไม่ซ้ำกัน"""
    if g.random() < .5:
        x, y = x.flip(2), y.flip(2)
    k = int(g.integers(0, 4))
    x, y = x.rot90(k, (1, 2)), y.rot90(k, (1, 2))
    if g.random() < .4:
        s = int(SIZE * g.uniform(.7, 1))
        a, b = (int(v) for v in g.integers(0, SIZE - s + 1, 2))
        x = F.interpolate(x[:, a:a + s, b:b + s].permute(0, 3, 1, 2), SIZE, mode="bilinear").permute(0, 2, 3, 1)
        y = F.interpolate(y[:, None, a:a + s, b:b + s], SIZE, mode="bilinear")[:, 0]
    b = len(x)
    r = lambda lo, hi, *n: torch.from_numpy(g.uniform(lo, hi, (b, 1, 1, *(n or (1,))))).float()
    x = (x.clamp(min=0) ** r(.7, 1.45)) * r(.7, 1.15) * r(.93, 1.07, 3)
    grey = x.mean(3, keepdim=True)
    return (grey + (x - grey) * r(0, 1.3)).clamp(0, 1), y


def loss_of(z, y):
    p = z.sigmoid()
    dice = 1 - (2 * (p * y).sum((1, 2)) + 1) / (p.sum((1, 2)) + y.sum((1, 2)) + 1)
    return F.binary_cross_entropy_with_logits(z, y) + dice.mean()


def main(clean, prep, out, epochs=14, start=None, batch=48, lr=1.2e-3):
    torch.manual_seed(0)
    for folder in (prep, out):
        Path(folder).mkdir(parents=True, exist_ok=True)
    x, y = sheets(clean, prep)
    held = torch.zeros(len(x), dtype=bool)
    held[::25] = True  # เก็บไว้ดูว่ายังดีขึ้นอยู่ไหม
    use, look = (~held).nonzero()[:, 0], held.nonzero()[:, 0]
    model = Finder()
    if start:
        model.load_state_dict(torch.load(start, weights_only=True)["state"])
        lr /= 3
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=.05)
    batch = min(batch, len(use))
    steps = len(use) // batch
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: min(1, (i + 1) / 300) * (.02 + .49 * (1 + math.cos(math.pi * i / epochs / steps))))
    for epoch in range(epochs):
        t, g, order, losses = time.time(), np.random.default_rng(epoch), use[torch.randperm(len(use))], []
        model.train()
        for i in range(steps):
            j = order[i * batch:(i + 1) * batch]
            parts = [vary(x[k].float() / 255, y[k].float() / 255, g) for k in j.split(12)]
            a, b = (torch.cat(v) for v in zip(*parts))
            with torch.autocast("cpu", torch.bfloat16):
                z = model(a)
            loss = loss_of(z.float(), b)
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            opt.step(); sched.step()
            losses.append(loss.item())
        model.eval()
        with torch.no_grad():
            p = torch.cat([model(x[k].float() / 255) > 0 for k in look.split(64)])
        m = y[look] > 127
        iou = (p & m).sum((1, 2)) / (p | m).sum((1, 2)).clamp(min=1)
        print(f"epoch {epoch + 1} loss {np.mean(losses):.4f} overlap {iou.mean():.4f} below 0.9: {(iou < .9).float().mean():.3f} time {time.time() - t:.0f}s", flush=True)
        torch.save({"config": model.config, "state": model.state_dict(), "epoch": epoch + 1, "val": round(iou.mean().item(), 4)}, Path(out) / "finder.pt")


if __name__ == "__main__":
    main(*sys.argv[1:4], *map(int, sys.argv[4:5]), *sys.argv[5:6])
