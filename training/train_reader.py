"""ฝึกตัวอ่านชื่อเอกสารของ ViT จากค่าสุ่ม แล้ว train_vit.py จะนำไปเทรนต่อพร้อมทั้งหน้า
ใช้: python train_reader.py <โฟลเดอร์จาก prepare_lines.py> <โฟลเดอร์เก็บโมเดล> [จำนวนรอบ]"""
import math
import sys
import time
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from reader import Reader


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
    model = Reader()
    print(f"parameters {sum(p.numel() for p in model.parameters()):,}", flush=True)
    opt = torch.optim.AdamW(model.parameters(), lr=1.5e-3, weight_decay=.05)
    batch, steps = 128, 2 * len(titles) // 128
    total = epochs * steps
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda i: min(1, (i + 1) / 200) * .5 * (1 + math.cos(math.pi * i / total)))
    for epoch in range(epochs):
        t, g, losses = time.time(), np.random.default_rng(epoch), []
        torch.manual_seed(epoch)
        order = torch.cat([titles, rest[torch.randperm(len(rest))[:len(titles)]]])  # ชื่อเอกสารครึ่งหนึ่ง บรรทัดอื่นครึ่งหนึ่ง
        order = order[torch.randperm(len(order))]
        model.train()
        for i in range(steps):
            j = order[i * batch:(i + 1) * batch]
            with torch.autocast("cpu", torch.bfloat16):
                p = model(torch.cat([shift(part, g) for part in (x[j].float() / 255).split(16)]))
            loss = F.cross_entropy(p.float(), y[j], label_smoothing=.05)
            opt.zero_grad(); loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            opt.step(); sched.step()
            losses.append(loss.item())
        model.eval()
        with torch.no_grad(), torch.autocast("cpu", torch.bfloat16):
            p = torch.cat([model(v.float() / 255).float() for v in x[n:].split(512)]).argmax(1)
        ok, v = p == y[n:], y[n:]
        print(f"epoch {epoch + 1} loss {np.mean(losses):.3f} titles {ok[v > 0].float().mean():.3f} others {ok[v == 0].float().mean():.3f} time {time.time() - t:.0f}s", flush=True)
        torch.save({"config": model.config, "state": model.state_dict()}, out / "reader.pt")


if __name__ == "__main__":
    main()
