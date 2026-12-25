"""ตัวหากระดาษ: transformer ขนาดเล็กที่บอกว่าแต่ละจุดในภาพเป็นกระดาษหรือพื้นหลัง เขียนเองทั้งหมด ไม่มี convolution"""
import torch
from torch import nn

SIZE, PATCH = 192, 12  # ภาพถูกบีบเป็นสี่เหลี่ยมจัตุรัส แล้วตัดเป็น 16 x 16 ช่อง


class Finder(nn.Module):
    def __init__(self, dim=144, depth=5, heads=4):
        super().__init__()
        from vit import Block, grid_positions
        self.config = dict(dim=dim, depth=depth, heads=heads)
        n = SIZE // PATCH
        self.embed = nn.Sequential(nn.Linear(PATCH * PATCH * 3, dim), nn.LayerNorm(dim))
        self.pos = nn.Parameter(grid_positions(n, n, dim))
        self.blocks = nn.ModuleList(Block(dim, heads, .05) for _ in range(depth))
        self.norm, self.out = nn.LayerNorm(dim), nn.Linear(dim, PATCH * PATCH)
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.trunc_normal_(m.weight, std=.02)
                nn.init.zeros_(m.bias)

    def forward(self, x):
        """x: (จำนวน, 192, 192, 3) ค่า 0 ถึง 1 -> (จำนวน, 192, 192) ยิ่งมากยิ่งมั่นใจว่าเป็นกระดาษ"""
        b, n = x.shape[0], SIZE // PATCH
        x = x.reshape(b, n, PATCH, n, PATCH, 3).permute(0, 1, 3, 2, 4, 5).reshape(b, n * n, PATCH * PATCH * 3)
        x = self.embed(x * 2 - 1) + self.pos
        for block in self.blocks:
            x = block(x)
        x = self.out(self.norm(x)).reshape(b, n, n, PATCH, PATCH)
        return x.permute(0, 1, 3, 2, 4).reshape(b, SIZE, SIZE)
