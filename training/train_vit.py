"""เทรน ViT ขนาดเล็กจากศูนย์ (เริ่มจากค่าสุ่ม ไม่โหลดโมเดลสำเร็จรูป)
ใช้: python train_vit.py <โฟลเดอร์ financial-documents> <โฟลเดอร์เก็บโมเดล> [--epochs 80]
ถ้าหยุดกลางทาง รันคำสั่งเดิมซ้ำเพื่อเทรนต่อจากรอบล่าสุดได้"""
import argparse
import csv
import math
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import torch
from torch.nn import functional as F

from common import CLASSES, load_split
from vit import ViT

SIZE = 224


def augment(img, seed):
    """สุ่มหมุน ย่อขยาย เลื่อน บิดมุม และเปลี่ยนแสงสี เพื่อให้โมเดลไม่ท่องจำภาพเดิม (ไม่กลับซ้ายขวา เพราะตัวหนังสือจะผิด)"""
    g = np.random.default_rng(seed)
    n = img.shape[0]
    a, s = np.deg2rad(g.normal(0, 5)), g.uniform(.8, 1.2)
    corners = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * n / 2
    moved = (corners + g.uniform(-.05, .05, (4, 2)) * n) * s
    moved = moved @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]]) + n / 2 + g.uniform(-.06, .06, 2) * n
    m = cv2.getPerspectiveTransform(np.float32(corners + n / 2), np.float32(moved))
    out = cv2.warpPerspective(img, m, (n, n), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
    if g.random() < .3:
        out[:] = out.mean(2, keepdims=True)
    out = (out - 128) * g.uniform(.7, 1.3) + 128 + g.uniform(-25, 25) + g.uniform(-12, 12, 3)
    return np.clip(out, 0, 255).astype(np.uint8)


def to_tensor(images):
    return torch.from_numpy(np.ascontiguousarray(images)).permute(0, 3, 1, 2).float().div_(127.5).sub_(1)


def predict(model, images, device, batch=128):
    model.eval()
    with torch.no_grad(), torch.autocast(device, torch.bfloat16):
        return torch.cat([model(to_tensor(images[i:i + batch]).to(device)).float().cpu() for i in range(0, len(images), batch)])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("out")
    ap.add_argument("--epochs", type=int, default=80)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(0)
    x, y, _ = load_split(args.data, "train", SIZE)
    vx, vy, _ = load_split(args.data, "val", SIZE)
    y, vy = torch.from_numpy(y), torch.from_numpy(vy)
    model = ViT(size=SIZE, classes=len(CLASSES)).to(device)
    print(f"parameters {sum(p.numel() for p in model.parameters()):,}  device {device}", flush=True)
    opt = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=.05)
    steps = len(x) // args.batch
    warm, total = 5 * steps, args.epochs * steps
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda i: (i + 1) / warm if i < warm else .5 * (1 + math.cos(math.pi * (i - warm) / (total - warm))))
    start, best, log, resume = 0, 0., [], out / "vit_resume.pt"
    if resume.exists():
        c = torch.load(resume, weights_only=True)
        model.load_state_dict(c["model"]); opt.load_state_dict(c["opt"]); sched.load_state_dict(c["sched"])
        start, best, log = c["epoch"] + 1, c["best"], c["log"]
    pool = ThreadPoolExecutor()
    for epoch in range(start, args.epochs):
        t, losses = time.time(), []
        model.train()
        order = np.random.default_rng(epoch).permutation(len(x))
        for i in range(steps):
            idx = order[i * args.batch:(i + 1) * args.batch]
            xb = np.stack(list(pool.map(lambda j: augment(x[j], (epoch, int(j))), idx)))
            with torch.autocast(device, torch.bfloat16):
                logits = model(to_tensor(xb).to(device))
            loss = F.cross_entropy(logits.float(), y[idx].to(device), label_smoothing=.1)
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            opt.step(); sched.step()
            losses.append(loss.item())
        acc = (predict(model, vx, device).argmax(1) == vy).float().mean().item()
        log.append([epoch + 1, round(float(np.mean(losses)), 4), round(acc, 4), round(time.time() - t, 1)])
        print("epoch {} loss {} val {} time {}s".format(*log[-1]), flush=True)
        if acc >= best:  # เก็บรอบที่ได้คะแนน val ดีที่สุด
            best = acc
            torch.save({"config": model.config, "state": model.state_dict(), "epoch": epoch + 1, "val": acc}, out / "vit.pt")
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "sched": sched.state_dict(),
                    "epoch": epoch, "best": best, "log": log}, resume)
    with open(out / "vit_log.csv", "w", newline="") as fh:
        csv.writer(fh).writerows([["epoch", "train_loss", "val_accuracy", "seconds"], *log])


if __name__ == "__main__":
    main()
