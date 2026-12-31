"""เทรนตัวที่ดูว่าตัวหนังสือตั้งตรง กลับหัว หรือตะแคง จากศูนย์ คำตอบมาจากการหมุนภาพเอง จึงไม่ต้องติดป้ายเพิ่ม
ใช้: python train_orient.py <โฟลเดอร์ financial-documents> <โฟลเดอร์จาก prepare.py> <โฟลเดอร์เก็บโมเดล> [จำนวนรอบ]"""
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import torch
from torch.nn import functional as F

from common import read_rows
from lines import text_lines
from orient import SEEN, decide, scores, turn
from paper import Paper
from pipeline import shrink, zoom
from reader import Reader
from train_reader import shift


finder = None


def four_ways(path):
    global finder
    cv2.setNumThreads(1)
    finder = finder or Paper()
    img = finder.straighten(shrink(zoom(cv2.imread(path), finder)))
    return np.stack([text_lines(turn(img, a)) for a in range(4)])


def turned_lines(data, prep, split, step):
    file = Path(prep) / f"{split}_turned_lines.npy"
    if not file.exists():
        with ProcessPoolExecutor() as pool:
            np.save(file, np.stack(list(pool.map(four_ways, [str(Path(data) / r["file"]) for r in read_rows(data, split)][::step], chunksize=16))))
    return np.load(file)


def main(data, prep, out, epochs=6, batch=128):
    torch.manual_seed(0)
    Path(out).mkdir(parents=True, exist_ok=True)
    lines, val = turned_lines(data, prep, "train", 6), turned_lines(data, prep, "val", 2)
    found = lines.max((3, 4)) > 0
    x = torch.from_numpy(lines[found])
    y = torch.from_numpy(np.broadcast_to(SEEN[None, :, None], found.shape)[found].copy())
    model = Reader(dim=96, depth=3, heads=3, classes=3, words=0)
    opt = torch.optim.AdamW(model.parameters(), lr=1.5e-3, weight_decay=.05)
    steps = len(y) // batch
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: min(1, (i + 1) / 200) * .5 * (1 + math.cos(math.pi * i / epochs / steps)))
    for epoch in range(epochs):
        t, g, order, losses = time.time(), np.random.default_rng(epoch), torch.randperm(len(y)), []
        model.train()
        for i in range(steps):
            j = order[i * batch:(i + 1) * batch]
            with torch.autocast("cpu", torch.bfloat16):
                z = model(torch.cat([shift(part, g) for part in (x[j].float() / 255).split(16)]))
            loss = F.cross_entropy(z.float(), y[j], label_smoothing=.03)
            opt.zero_grad(); loss.backward()
            opt.step(); sched.step()
            losses.append(loss.item())
        print(f"epoch {epoch + 1} loss {np.mean(losses):.4f} time {time.time() - t:.0f}s", flush=True)
    model.eval()
    with torch.no_grad():
        flat = torch.from_numpy(val.reshape(-1, *val.shape[3:]))
        logp = torch.cat([model(v.float() / 255) for v in flat.split(512)]).log_softmax(1).numpy().reshape(*val.shape[:3], 3)
    s = scores(logp, val.max((3, 4)) > 0)
    for a in range(4):  # ภาพที่หมุนมา a ครั้ง คะแนนก็เลื่อนไป a ตำแหน่ง
        print(f"val turned {a * 90}: ends upright {(decide(np.roll(s, -a, axis=1)) == (4 - a) % 4).mean():.3f}")
    torch.save({"config": model.config, "state": model.state_dict()}, Path(out) / "orient.pt")


if __name__ == "__main__":
    main(*sys.argv[1:4], *map(int, sys.argv[4:5]))
