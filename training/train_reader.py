"""ฝึกตัวอ่านบรรทัดของ ViT จากค่าสุ่ม แล้ว train_vit.py จะนำไปเทรนต่อพร้อมทั้งหน้า
ชื่อเอกสารเรียนจากหัวกระดาษที่รู้ตำแหน่งชื่อ ส่วนคำในเนื้อหาเรียนจากทุกบรรทัดในชุดเทรน โดยใช้ประเภทของเอกสารนั้นเป็นคำตอบ
ใช้: python train_reader.py <โฟลเดอร์จาก prepare.py และ prepare_lines.py> <โฟลเดอร์เก็บโมเดล> [จำนวนรอบ] [reader.pt ที่จะเรียนต่อ]"""
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from reader import Reader, widen


def shift(x, g):
    """เลื่อนบรรทัดเล็กน้อยและปรับความเข้ม"""
    dx, dy = int(g.integers(-6, 7)), int(g.integers(-3, 4))
    return torch.roll(x, (dy, dx), (1, 2)) * float(g.uniform(.7, 1.1))


def main():
    data, out, epochs = Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 12
    out.mkdir(parents=True, exist_ok=True)
    torch.manual_seed(0)
    d = np.load(data / "lines.npz")
    x, y, n = torch.from_numpy(d["x"]), torch.from_numpy(d["y"]).long(), int(d["train"])
    titles, rest = torch.nonzero(y[:n] > 0)[:, 0], torch.nonzero(y[:n] == 0)[:, 0]
    pages, labels = [np.load(data / f"train_{size}lines.npy", mmap_mode="r") for size in ("", "small_")], np.load(data / "train_y.npy")
    where = np.concatenate([np.insert(np.argwhere(np.stack([v.any((1, 2)) for v in p])), 0, k, 1) for k, p in enumerate(pages)])  # (ขนาดภาพ, ภาพ, บรรทัด) ที่มีตัวหนังสือ
    held, held_y = np.concatenate([np.load(data / f"val_{size}lines.npy") for size in ("", "small_")]), np.tile(np.load(data / "val_y.npy"), 2)
    model, rate = Reader(), 1.5e-3
    if len(sys.argv) > 4:  # เรียนต่อจากตัวอ่านเดิม
        model.load_state_dict(widen(torch.load(sys.argv[4], weights_only=True)["state"], model.state_dict()))
        rate = 5e-4
    print(f"parameters {sum(p.numel() for p in model.parameters()):,}", flush=True)
    opt = torch.optim.AdamW(model.parameters(), lr=rate, weight_decay=.05)
    batch, steps = 128, 2 * len(titles) // 128
    total = epochs * steps
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: min(1, (i + 1) / 200) * .5 * (1 + math.cos(math.pi * i / total)))
    for epoch in range(epochs):
        t, g, losses = time.time(), np.random.default_rng(epoch), []
        torch.manual_seed(epoch)
        order = torch.cat([titles, rest[torch.randperm(len(rest))[:len(titles)]]])  # ชื่อเอกสารครึ่งหนึ่ง บรรทัดอื่นครึ่งหนึ่ง
        order = order[torch.randperm(len(order))]
        body = where[g.permutation(len(where))[:steps * batch]]
        model.train()
        for i in range(steps):
            j = order[i * batch:(i + 1) * batch]
            b = body[i * batch:(i + 1) * batch]
            text = torch.cat([x[j], torch.from_numpy(np.stack([pages[k][a, c] for k, a, c in b]))])
            with torch.autocast("cpu", torch.bfloat16):
                s = model.summary(torch.cat([shift(part, g) for part in (text.float() / 255).split(16)]))
                p, w = model.out(s[:len(j)]), model.words(s[len(j):])
            loss = F.cross_entropy(p.float(), y[j], label_smoothing=.05) + .5 * F.cross_entropy(w.float(), torch.from_numpy(labels[b[:, 1]]), label_smoothing=.05)
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            opt.step(); sched.step()
            losses.append(loss.item())
        model.eval()
        with torch.no_grad(), torch.autocast("cpu", torch.bfloat16):
            p = torch.cat([model(v.float() / 255).float() for v in x[n:].split(512)]).argmax(1)
            w = torch.cat([model.words(model.summary(v.float() / 255)).float() for v in torch.from_numpy(held).flatten(0, 1).split(512)])
        w = w.log_softmax(1).clamp(min=-4).numpy().reshape(*held.shape[:2], -1) * held.any((2, 3))[..., None]
        ok, v = p == y[n:], y[n:]
        print(f"epoch {epoch + 1} loss {np.mean(losses):.3f} titles {ok[v > 0].float().mean():.3f} others {ok[v == 0].float().mean():.3f} type from words alone {(w.sum(1).argmax(1) == held_y).mean():.3f} time {time.time() - t:.0f}s", flush=True)
        torch.save({"config": model.config, "state": model.state_dict()}, out / "reader.pt")


if __name__ == "__main__":
    main()
