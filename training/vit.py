"""Vision Transformer (ViT) ขนาดเล็ก เขียนเองทั้งหมด ไม่มี convolution (ไม่มี CNN)

ภาพถูกตัดเป็นช่องสี่เหลี่ยมเล็ก ๆ (patch) แต่ละช่องคลี่เป็นแถวตัวเลขแล้วผ่านชั้น Linear ธรรมดา
จากนั้น self-attention ให้ทุกช่อง "มอง" กันและกัน เพื่อเรียนรู้ว่าส่วนต่าง ๆ ของเอกสารสัมพันธ์กันอย่างไร
"""
import torch
from torch import nn
from torch.nn import functional as F


class Block(nn.Module):
    def __init__(self, dim, heads, drop):
        super().__init__()
        self.heads, self.drop = heads, drop
        self.norm1, self.norm2 = nn.LayerNorm(dim), nn.LayerNorm(dim)
        self.qkv, self.proj = nn.Linear(dim, dim * 3), nn.Linear(dim, dim)
        self.mlp = nn.Sequential(nn.Linear(dim, dim * 4), nn.GELU(), nn.Linear(dim * 4, dim))

    def skip(self, x):
        """stochastic depth: ตอนเทรนสุ่มข้ามบางชั้น ช่วยกันการท่องจำ"""
        if not self.training or self.drop == 0:
            return x
        keep = (torch.rand(x.shape[0], 1, 1) >= self.drop).to(x.dtype)
        return x * keep / (1 - self.drop)

    def forward(self, x):
        b, n, d = x.shape
        q, k, v = self.qkv(self.norm1(x)).reshape(b, n, 3, self.heads, d // self.heads).permute(2, 0, 3, 1, 4)
        a = F.scaled_dot_product_attention(q, k, v).transpose(1, 2).reshape(b, n, d)
        x = x + self.skip(self.proj(a))
        return x + self.skip(self.mlp(self.norm2(x)))


def grid_positions(n, dim):
    """ค่าเริ่มต้นที่บอกตำแหน่งแถว/คอลัมน์ของแต่ละช่อง เป็นคลื่น sin/cos (โมเดลปรับต่อได้ระหว่างเทรน)"""
    freq = 1 / 100 ** (torch.arange(dim // 4) / (dim // 4))
    wave = torch.arange(n)[:, None] * freq[None]
    wave = torch.cat([wave.sin(), wave.cos()], 1)  # (n, dim/2)
    return torch.cat([wave[:, None].expand(n, n, -1), wave[None].expand(n, n, -1)], 2).reshape(1, n * n, dim)


class ViT(nn.Module):
    def __init__(self, size=224, patch=16, dim=192, depth=6, heads=3, classes=10, drop=0.1):
        super().__init__()
        self.config = dict(size=size, patch=patch, dim=dim, depth=depth, heads=heads, classes=classes, drop=drop)
        self.patch = patch
        # ใช้ Linear แทน Conv2d และมี LayerNorm ก่อน/หลัง เพื่อให้เส้นจาง ๆ บนกระดาษขาวเด่นขึ้น
        self.embed = nn.Sequential(nn.LayerNorm(patch * patch * 3), nn.Linear(patch * patch * 3, dim), nn.LayerNorm(dim))
        self.stats = nn.Linear(6, dim)  # ความสว่างและความเข้มของเส้นในแต่ละช่อง (ค่าที่ LayerNorm ตัดทิ้ง)
        self.pos = nn.Parameter(grid_positions(size // patch, dim))
        self.blocks = nn.ModuleList(Block(dim, heads, drop * i / max(1, depth - 1)) for i in range(depth))
        self.norm, self.head = nn.LayerNorm(dim), nn.Linear(dim, classes)
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.trunc_normal_(m.weight, std=0.02)
                nn.init.zeros_(m.bias)

    def forward(self, x):  # x: (จำนวนภาพ, 3, size, size) ค่าประมาณ -1 ถึง 1
        b, c, h, w = x.shape
        p = self.patch
        x = (x - x.mean((1, 2, 3), keepdim=True)) / (x.std((1, 2, 3), keepdim=True) + 1e-3)  # ปรับแสงของทั้งภาพ
        x = x.reshape(b, c, h // p, p, w // p, p).permute(0, 2, 4, 3, 5, 1).reshape(b, -1, p * p * c)
        rgb = x.reshape(b, x.shape[1], p * p, c)
        x = self.embed(x) + self.stats(torch.cat([rgb.mean(2), rgb.std(2)], 2)) + self.pos
        for block in self.blocks:
            x = block(x)
        return self.head(self.norm(x).mean(1))
