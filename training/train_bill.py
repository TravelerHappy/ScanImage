"""เทรนตัวบอกชนิดบิล (ค่าไฟฟ้า ค่าน้ำประปา หรือไม่ใช่) โมเดลทั้ง 3 ตัวใช้ร่วมกัน เหมือนตัวหากระดาษและตัวดูทิศ
ใช้: python train_bill.py <โฟลเดอร์ financial-documents> <โฟลเดอร์จาก prepare.py> <โฟลเดอร์ที่มี reader.pt>
ได้ bill.pt ในโฟลเดอร์เดียวกับ reader.pt เว็บถามตัวนี้ต่อเมื่อโมเดลที่ผู้ใช้เลือกตอบว่าเป็นใบแจ้งหนี้
เคยลองใช้ HOG กับ SVM และ Random Forest ทำหน้าที่นี้ แต่บอกชนิดได้ไม่ถึง 1 ใน 4 ของบิล เพราะคำว่าไฟฟ้าหรือประปาอยู่ตรงไหนของบรรทัดก็ได้"""
import sys
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from bill import KINDS, BillReader
from common import CLASSES, bill_kinds, read_rows

OTHERS = {"invoice": 4500, "receipt": 1500, "": 2000}  # ภาพที่ไม่ใช่บิลน้ำไฟ ส่วนใหญ่เป็นใบแจ้งหนี้ เพราะเว็บถามเฉพาะเมื่อตอบว่าเป็นใบแจ้งหนี้
EPOCHS, BATCH = 12, 64


def train(model, read, found, y):
    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=1e-3, weight_decay=.05)
    steps = len(y) // BATCH
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, EPOCHS * steps)
    model.train()
    for epoch in range(EPOCHS):
        order = torch.randperm(len(y))
        for i in range(steps):
            j = order[i * BATCH:(i + 1) * BATCH]
            keep = found[j] * (torch.rand(len(j), found.shape[1], 1) > .25)  # ซ่อนบางบรรทัด จะได้ไม่พึ่งชื่อเอกสารอย่างเดียว
            keep = torch.where(keep.any(1, keepdim=True), keep, found[j])
            loss = F.cross_entropy(model.classify(read[j], keep), y[j], torch.tensor([1., 1.5, 1.5]), label_smoothing=.05)
            opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    return model.eval()


def main(data, prep, runs):
    data, prep, runs = map(Path, (data, prep, runs))
    torch.manual_seed(0)
    rows, held = read_rows(data, "train"), read_rows(data, "val")
    kind, truth = (np.array([KINDS.index(k) for k in bill_kinds(data, r)]) for r in (rows, held))
    label = np.array([r["label"] if r["label"] in OTHERS else "" for r in rows])
    g = np.random.default_rng(0)
    use = np.sort(np.concatenate([np.flatnonzero(kind > 0), *(g.permutation(np.flatnonzero((kind == 0) & (label == k)))[:n] for k, n in OTHERS.items())]))
    model = BillReader()
    model.reader.load_state_dict(torch.load(runs / "reader.pt", weights_only=True)["state"])
    model.eval()

    def summaries(lines):
        with torch.no_grad():
            part = lambda v: model.reader.summary(torch.from_numpy(np.ascontiguousarray(v)).float().flatten(0, 1) / 255).unflatten(0, v.shape[:2])
            return torch.cat([part(v) for v in np.array_split(lines, max(1, len(lines) // 32))]), torch.from_numpy(lines.any((2, 3))).float()[..., None]

    read, found = map(torch.cat, zip(*(summaries(np.load(prep / f"train_{size}lines.npy", mmap_mode="r")[use]) for size in ("", "small_"))))
    train(model, read, found, torch.from_numpy(np.tile(kind[use], 2)))
    with torch.no_grad():
        p = model.classify(*summaries(np.load(prep / "val_lines.npy"))).softmax(1).numpy()
    invoice = np.array([r["label"] == "invoice" for r in held])
    for sure in (.5, .6, .7, .8, .9):
        told = np.where(p.max(1) >= sure, p.argmax(1), 0)
        bill, other = invoice & (truth > 0), invoice & (truth == 0)
        print(f"sure {sure}: right {(told == truth)[bill].mean():.3f} wrong {((told > 0) & (told != truth))[bill].mean():.3f} | other invoices called a bill {(told > 0)[other].mean():.3f}")
    torch.save({"config": model.config, "state": model.state_dict()}, runs / "bill.pt")


if __name__ == "__main__":
    main(*sys.argv[1:4])
