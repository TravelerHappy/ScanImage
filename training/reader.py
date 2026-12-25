"""ตัวอ่านบรรทัดของ ViT: transformer ขนาดเล็กที่ดูทีละบรรทัด เขียนเองทั้งหมด ไม่มี convolution
ตอบสองเรื่อง: บรรทัดนี้เป็นชื่อเอกสารแบบไหน (out) และคำในบรรทัดนี้มักอยู่ในเอกสารประเภทใด (words)"""
import torch
from torch import nn

from lines import LINE_H, LINE_W

PATCH_H, PATCH_W = 16, 8


class Reader(nn.Module):
    def __init__(self, dim=128, depth=4, heads=4, classes=10, words=11):
        super().__init__()
        from vit import Block, grid_positions
        self.config = dict(dim=dim, depth=depth, heads=heads, classes=classes, words=words)
        self.embed = nn.Sequential(nn.Linear(PATCH_H * PATCH_W, dim), nn.LayerNorm(dim))
        self.pos = nn.Parameter(grid_positions(LINE_H // PATCH_H, LINE_W // PATCH_W, dim))
        self.blocks = nn.ModuleList(Block(dim, heads, .05) for _ in range(depth))
        self.norm, self.out = nn.LayerNorm(dim), nn.Linear(dim, classes)
        self.words = nn.Linear(dim, words) if words else None
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.trunc_normal_(m.weight, std=.02)
                nn.init.zeros_(m.bias)

    def summary(self, x):
        """x: (จำนวน, สูง 32, กว้าง 160) ค่า 0 ถึง 1 -> สรุปหนึ่งแถวตัวเลขต่อหนึ่งบรรทัด"""
        b, h, w = x.shape
        x = x.reshape(b, h // PATCH_H, PATCH_H, w // PATCH_W, PATCH_W).permute(0, 1, 3, 2, 4).reshape(b, -1, PATCH_H * PATCH_W)
        x = self.embed(x * 2 - .5) + self.pos
        for block in self.blocks:
            x = block(x)
        return self.norm(x.mean(1))

    def forward(self, x):
        return self.out(self.summary(x))


def widen(old, new):
    """นำค่าที่เทรนไว้แล้วมาใส่โมเดลที่มีคำตอบเพิ่มขึ้น ส่วนของคำตอบใหม่คงค่าสุ่มไว้"""
    out = {}
    for name, v in new.items():
        out[name] = v.clone()
        if name in old:
            part = tuple(slice(0, min(a, b)) for a, b in zip(old[name].shape, v.shape))
            out[name][part] = old[name][part]
    return out
