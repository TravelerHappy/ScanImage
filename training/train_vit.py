"""เทรน ViT ขนาดเล็กจากศูนย์ (เริ่มจากค่าสุ่ม ไม่โหลดโมเดลสำเร็จรูป)
ใช้: python train_vit.py <โฟลเดอร์จาก prepare.py> <โฟลเดอร์เก็บโมเดล> [--epochs 56] [--share 1.0]
โฟลเดอร์เก็บโมเดลต้องมี reader.pt จาก train_reader.py อยู่ก่อน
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
from common import CLASSES
from vit import ViT

PAPER_SHARE = .65  # สัดส่วนภาพที่ใช้แบบหากระดาษแล้ว ที่เหลือใช้ภาพเต็มที่ติดพื้นหลัง


def to_tensor(images):
    return torch.from_numpy(np.ascontiguousarray(images)).permute(0, 3, 1, 2).float().div_(127.5).sub_(1)


def line_tensor(lines):
    return torch.from_numpy(np.ascontiguousarray(lines)).float().div_(255)


def predict(model, pages, lines, device, batch=128):
    model.eval()
    with torch.no_grad(), torch.autocast(device, torch.bfloat16):
        return torch.cat([model(to_tensor(pages[i:i + batch]).to(device), line_tensor(lines[i:i + batch]).to(device)).float().cpu().softmax(1)
                          for i in range(0, len(pages), batch)])


def subset(y, share):
    """เลือกภาพบางส่วนโดยให้ทุกประเภทมีจำนวนเท่ากัน ใช้ทำ learning curve"""
    g = np.random.default_rng(0)
    return np.sort(np.concatenate([g.permutation(np.flatnonzero(y == c))[:round((y == c).sum() * share)] for c in range(len(CLASSES))]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("out")
    ap.add_argument("--epochs", type=int, default=56, help="จำนวนรอบเมื่อใช้ภาพครบ ถ้าใช้ภาพบางส่วน จำนวนครั้งที่เรียนยังเท่าเดิม")
    ap.add_argument("--share", type=float, default=1.)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    args = ap.parse_args()
    out, data = Path(args.out), Path(args.data)
    out.mkdir(parents=True, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(0)
    load = lambda n: np.load(data / f"{n}.npy", mmap_mode="r")
    pages, lines = [load("train_full"), load("train_paper")], load("train_lines")
    y, vy = load("train_y")[:], torch.from_numpy(load("val_y")[:])
    chosen = subset(y, args.share)
    model = ViT(classes=len(CLASSES))
    model.reader.load_state_dict(torch.load(out / "reader.pt", weights_only=True)["state"])
    model = model.to(device)
    print(f"parameters {sum(p.numel() for p in model.parameters()):,}  device {device}  images {len(chosen)}", flush=True)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr, weight_decay=.05)
    steps = len(y) // args.batch
    warm, total = 4 * steps, args.epochs * steps
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda i: (i + 1) / warm if i < warm else .5 * (1 + math.cos(math.pi * (i - warm) / (total - warm))))
    start, best, log, resume = 0, 0., [], out / "vit_resume.pt"
    if resume.exists():
        c = torch.load(resume, weights_only=True)
        model.load_state_dict(c["model"]); opt.load_state_dict(c["opt"]); sched.load_state_dict(c["sched"])
        start, best, log = c["epoch"] + 1, c["best"], c["log"]
    pool = ThreadPoolExecutor()

    def example(j, use_paper, seed):
        g = np.random.default_rng((*seed, 1))
        text = np.roll(lines[j], g.integers((-2, -4), (3, 5)), (1, 2)) * g.uniform(.75, 1.)
        text[g.random(len(text)) < .1] = 0  # สุ่มซ่อนบางบรรทัด โมเดลจะได้ไม่พึ่งชื่อเอกสารอย่างเดียว
        return augment(pages[use_paper][j], seed), text.astype(np.uint8)

    for epoch in range(start, args.epochs):
        t, losses = time.time(), []
        model.train()
        g = np.random.default_rng(epoch)
        order = np.concatenate([g.permutation(chosen) for _ in range(math.ceil(steps * args.batch / len(chosen)))])
        batches = [order[i * args.batch:(i + 1) * args.batch] for i in range(steps)]

        def make(i):
            pick = np.random.default_rng((epoch, i)).random(args.batch) < PAPER_SHARE
            a = [example(int(j), int(p), (epoch, i, n)) for n, (j, p) in enumerate(zip(batches[i], pick))]
            return np.stack([v[0] for v in a]), np.stack([v[1] for v in a])

        ahead = [pool.submit(make, i) for i in range(min(4, steps))]
        for i in range(steps):
            page, text = ahead.pop(0).result()
            if i + 4 < steps:
                ahead.append(pool.submit(make, i + 4))
            with torch.autocast(device, torch.bfloat16):
                logits = model(to_tensor(page).to(device), line_tensor(text).to(device))
            loss = F.cross_entropy(logits.float(), torch.from_numpy(y[batches[i]]).to(device), label_smoothing=.1)
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            opt.step(); sched.step()
            losses.append(loss.item())
        p = predict(model, load("val_full"), load("val_lines"), device) + predict(model, load("val_paper"), load("val_lines"), device)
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
