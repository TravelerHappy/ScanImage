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
from torch.optim.swa_utils import AveragedModel, get_ema_multi_avg_fn

from augment import augment
from common import CLASSES, Pages
from reader import widen
from vit import ViT

MEAN_DECAY = .998  # เฉลี่ยน้ำหนักจากประมาณ 500 ชุดล่าสุด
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


COPIES = 3


def read_lines(reader, lines, file, batch=1024):
    """ให้ reader อ่านทุกบรรทัดไว้ล่วงหน้า เพราะ reader ไม่เปลี่ยนแล้วตอนเทรน ViT แต่ละชุดขยับบรรทัดต่างกันเล็กน้อย
    คืน (ชุด, ภาพ, บรรทัด, สรุป) และบอกว่าบรรทัดไหนมีตัวหนังสือ เก็บลง file เพื่อเทรนต่อได้เร็วเมื่อหยุดกลางทาง"""
    if file.exists():
        c = torch.load(file, weights_only=True)
        return c["read"], c["found"]
    found = torch.from_numpy(np.stack([lines[i].any((1, 2)) for i in range(len(lines))]))
    read = torch.zeros(COPIES, *found.shape, reader.config["dim"], dtype=torch.bfloat16)
    where, device = found.nonzero(), reader.pos.device
    reader.eval()
    with torch.no_grad(), torch.autocast(device.type, torch.bfloat16):
        for w in where.split(batch):
            i, k = w.T
            clean = torch.from_numpy(np.stack([lines[a, b] for a, b in w.tolist()]))
            for c in range(COPIES):
                g = np.random.default_rng((c, *w[0].tolist()))
                x = clean if c == 0 else torch.roll(clean, (int(g.integers(-2, 3)), int(g.integers(-4, 5))), (1, 2)) * float(g.uniform(.75, 1))
                read[c, i, k] = reader.summary(x.to(device).float() / 255).to("cpu", torch.bfloat16)
    torch.save({"read": read, "found": found}, file)
    return read, found


def subset(y, share):
    """เลือกภาพบางส่วนโดยให้ทุกประเภทมีจำนวนเท่ากัน ใช้ทำ learning curve"""
    g = np.random.default_rng(0)
    return np.sort(np.concatenate([g.permutation(np.flatnonzero(y == c))[:round((y == c).sum() * share)] for c in range(len(CLASSES))]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("out")
    ap.add_argument("--epochs", type=int, default=32, help="จำนวนรอบเมื่อใช้ภาพครบ ถ้าใช้ภาพบางส่วน จำนวนครั้งที่เรียนยังเท่าเดิม")
    ap.add_argument("--share", type=float, default=1.)
    ap.add_argument("--batch", type=int, default=64)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--start", help="vit.pt ที่จะเรียนต่อ")
    args = ap.parse_args()
    out, data = Path(args.out), Path(args.data)
    out.mkdir(parents=True, exist_ok=True)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(0)
    load = lambda n: np.load(data / f"{n}.npy", mmap_mode="r")
    # แต่ละภาพมีสองขนาด (ขนาดเดิมและภาพเล็ก) แต่ละครั้งที่เรียนสุ่มใช้ขนาดเดียว
    pages, lines = [[Pages(data / f"train_{size}{kind}") for kind in ("full", "paper")] for size in ("", "small_")], [load("train_lines"), load("train_small_lines")]
    y, vy = load("train_y")[:], torch.from_numpy(np.array(load("val_y")))
    chosen = subset(y, args.share)
    model = ViT(classes=len(CLASSES))
    model.reader.load_state_dict(torch.load(out / "reader.pt", weights_only=True)["state"])
    if args.start:
        old = torch.load(args.start, weights_only=True)["state"]
        model.load_state_dict(widen({k: v for k, v in old.items() if not k.startswith("reader.")}, model.state_dict()))
    model = model.to(device)
    print(f"parameters {sum(p.numel() for p in model.parameters()):,}  device {device}  images {len(chosen)}", flush=True)
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=args.lr, weight_decay=.05)
    steps = len(y) // args.batch
    warm, total = 4 * steps, args.epochs * steps
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda i: (i + 1) / warm if i < warm else .5 * (1 + math.cos(math.pi * (i - warm) / (total - warm))))
    # ค่าเฉลี่ยของน้ำหนักช่วงท้าย ๆ นิ่งกว่าน้ำหนักของชุดล่าสุดชุดเดียว โมเดลที่วัดผลและเก็บไว้คือตัวเฉลี่ยนี้
    mean = AveragedModel(model, multi_avg_fn=get_ema_multi_avg_fn(MEAN_DECAY))
    start, best, log, resume = 0, 0., [], out / "vit_resume.pt"
    if resume.exists():
        c = torch.load(resume, weights_only=True)
        model.load_state_dict(c["model"]); opt.load_state_dict(c["opt"]); sched.load_state_dict(c["sched"]); mean.load_state_dict(c["mean"])
        start, best, log = c["epoch"] + 1, c["best"], c["log"]
    pool = ThreadPoolExecutor()

    t = time.time()
    read = [read_lines(model.reader, v, out / f"vit_lines{k}.pt") for k, v in enumerate(lines)]
    print(f"lines read in {time.time() - t:.0f}s", flush=True)

    for epoch in range(start, args.epochs):
        t, losses = time.time(), []
        model.train()
        g = np.random.default_rng(epoch)
        order = np.concatenate([g.permutation(chosen) for _ in range(math.ceil(steps * args.batch / len(chosen)))])
        batches = [order[i * args.batch:(i + 1) * args.batch] for i in range(steps)]

        def make(i):
            g = np.random.default_rng((epoch, i))
            pick, size = g.random(args.batch) < PAPER_SHARE, g.integers(0, 2, args.batch)
            return np.stack([augment(pages[k][int(p)][int(j)], (epoch, i, n)) for n, (j, p, k) in enumerate(zip(batches[i], pick, size))]), size

        ahead = [pool.submit(make, i) for i in range(min(4, steps))]
        for i in range(steps):
            (page, size), j = ahead.pop(0).result(), torch.from_numpy(batches[i])
            found = torch.stack([read[k][1][a] for k, a in zip(size, batches[i])])
            summary = torch.stack([read[k][0][c, a] for k, a, c in zip(size, batches[i], torch.randint(COPIES, (len(j),)).tolist())])
            # สุ่มซ่อนบางบรรทัด และบางภาพซ่อนบรรทัดตัวใหญ่ทั้งหมด โมเดลจะได้ไม่พึ่งชื่อเอกสารอย่างเดียว
            hide = torch.rand(len(j), found.shape[1])
            hide[:, :3] -= (torch.rand(len(j), 1) < .15) * 1.
            seen = (found & (hide > .1)).float()[..., None]
            if i + 4 < steps:
                ahead.append(pool.submit(make, i + 4))
            with torch.autocast(device, torch.bfloat16):
                logits = model.classify(to_tensor(page).to(device), summary.to(device), seen.to(device))
            loss = F.cross_entropy(logits.float(), torch.from_numpy(y[batches[i]]).to(device), label_smoothing=.1)
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            opt.step(); sched.step(); mean.update_parameters(model)
            losses.append(loss.item())
        ok = [(sum(predict(mean.module, load(f"val_{size}{kind}"), load(f"val_{size}lines"), device) for kind in ("full", "paper")).argmax(1) == vy).float().mean().item() for size in ("", "small_")]
        acc = sum(ok) / 2
        log.append([epoch + 1, round(float(np.mean(losses)), 4), round(acc, 4), round(time.time() - t, 1)])
        print(f"val {ok[0]:.4f} small images {ok[1]:.4f}", end="  ")
        print("epoch {} loss {} val {} time {}s".format(*log[-1]), flush=True)
        if acc >= best:  # เก็บรอบที่ได้คะแนน val ดีที่สุด
            best = acc
            torch.save({"config": model.config, "state": mean.module.state_dict(), "epoch": epoch + 1, "val": acc}, out / "vit.pt")
        torch.save({"model": model.state_dict(), "opt": opt.state_dict(), "sched": sched.state_dict(), "mean": mean.state_dict(),
                    "epoch": epoch, "best": best, "log": log}, resume)
    with open(out / "vit_log.csv", "w", newline="") as fh:
        csv.writer(fh).writerows([["epoch", "train_loss", "val_accuracy", "seconds"], *log])


if __name__ == "__main__":
    main()
