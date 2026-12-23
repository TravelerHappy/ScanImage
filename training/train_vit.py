"""เทรน ViT ขนาดเล็กจากศูนย์ (เริ่มจากค่าสุ่ม ไม่โหลดโมเดลสำเร็จรูป)
ใช้: python train_vit.py <โฟลเดอร์ financial-documents> <โฟลเดอร์เก็บโมเดล> [--epochs 80]
ถ้าหยุดกลางทาง รันคำสั่งเดิมซ้ำเพื่อเทรนต่อจากรอบล่าสุดได้"""
import argparse
import csv
import math
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from augment import augment
from common import CLASSES, load_split
from vit import ViT

SIZE = 224
PAPER_SHARE = .65  # สัดส่วนภาพที่ใช้แบบหากระดาษแล้ว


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
    # แต่ละภาพมี 2 แบบ: ภาพเต็มที่ติดพื้นหลัง กับภาพที่หากระดาษแล้วดัดให้ตรง โมเดลได้เรียนทั้งสองแบบ
    x, y, _ = load_split(args.data, "train", SIZE)
    sx, _, _ = load_split(args.data, "train", SIZE, paper=True)
    vx, vy, _ = load_split(args.data, "val", SIZE)
    vsx, _, _ = load_split(args.data, "val", SIZE, paper=True)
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
            pick = np.random.default_rng((epoch, i)).random(len(idx)) < PAPER_SHARE
            xb = np.stack(list(pool.map(lambda j, p: augment((sx if p else x)[j], (epoch, int(j))), idx, pick)))
            with torch.autocast(device, torch.bfloat16):
                logits = model(to_tensor(xb).to(device))
            loss = F.cross_entropy(logits.float(), y[idx].to(device), label_smoothing=.1)
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            opt.step(); sched.step()
            losses.append(loss.item())
        p = predict(model, vx, device).softmax(1) + predict(model, vsx, device).softmax(1)  # เฉลี่ยคำตอบจากทั้งสองแบบ
        acc = (p.argmax(1) == vy).float().mean().item()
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
