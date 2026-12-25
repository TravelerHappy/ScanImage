"""Vision Transformer (ViT) ขนาดเล็ก เขียนเองทั้งหมด ไม่มี convolution (ไม่มี CNN)

โมเดลดูเอกสารสองแบบพร้อมกัน
1. ทั้งหน้าแบบย่อ 224x224 เพื่อดูการจัดวาง ตัดเป็นช่องสี่เหลี่ยมเล็ก ๆ (patch) แต่ละช่องคลี่เป็นแถวตัวเลขแล้วผ่านชั้น Linear ธรรมดา
2. บรรทัดตัวหนังสือ (lines.py) ที่ Reader อ่านแล้ว ทั้งชื่อเอกสารและคำในเนื้อหา เพื่อแยก "ใบแจ้งหนี้" กับ "ใบกำกับภาษี"
จากนั้น self-attention ให้ทุกช่องและทุกบรรทัด "มอง" กันและกัน เพื่อเรียนรู้ว่าส่วนต่าง ๆ ของเอกสารสัมพันธ์กันอย่างไร
"""
import torch
from torch import nn
from torch.nn import functional as F

from lines import COUNT
from reader import Reader

PAGE = (224, 224)  # (สูง, กว้าง)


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
        keep = (torch.rand(x.shape[0], 1, 1, device=x.device) >= self.drop).to(x.dtype)
        return x * keep / (1 - self.drop)

    def forward(self, x):
        b, n, d = x.shape
        q, k, v = self.qkv(self.norm1(x)).reshape(b, n, 3, self.heads, d // self.heads).permute(2, 0, 3, 1, 4)
        a = F.scaled_dot_product_attention(q, k, v).transpose(1, 2).reshape(b, n, d)
        x = x + self.skip(self.proj(a))
        return x + self.skip(self.mlp(self.norm2(x)))


def grid_positions(rows, cols, dim):
    """ค่าเริ่มต้นที่บอกตำแหน่งแถว/คอลัมน์ของแต่ละช่อง เป็นคลื่น sin/cos (โมเดลปรับต่อได้ระหว่างเทรน)"""
    freq = 1 / 100 ** (torch.arange(dim // 4) / (dim // 4))
    def wave(n):
        w = torch.arange(n)[:, None] * freq[None]
        return torch.cat([w.sin(), w.cos()], 1)  # (n, dim/2)
    return torch.cat([wave(rows)[:, None].expand(rows, cols, -1), wave(cols)[None].expand(rows, cols, -1)], 2).reshape(1, rows * cols, dim)


class ViT(nn.Module):
    def __init__(self, patch=16, dim=192, depth=6, heads=3, classes=10, drop=0.1, keep=0.5):
        super().__init__()
        self.config = dict(patch=patch, dim=dim, depth=depth, heads=heads, classes=classes, drop=drop, keep=keep)
        self.patch, self.keep = patch, keep
        # ใช้ Linear แทน Conv2d และมี LayerNorm ก่อน/หลัง เพื่อให้เส้นจาง ๆ บนกระดาษขาวเด่นขึ้น
        self.embed = nn.Sequential(nn.LayerNorm(patch * patch * 3), nn.Linear(patch * patch * 3, dim), nn.LayerNorm(dim))
        self.stats = nn.Linear(6, dim)  # ความสว่างและความเข้มของเส้นในแต่ละช่อง (ค่าที่ LayerNorm ตัดทิ้ง)
        self.pos = nn.Parameter(grid_positions(PAGE[0] // patch, PAGE[1] // patch, dim))
        self.blocks = nn.ModuleList(Block(dim, heads, drop * i / max(1, depth - 1)) for i in range(depth))
        self.norm, self.head = nn.LayerNorm(dim), nn.Linear(dim, classes)
        reader = Reader()
        self.line = nn.Linear(reader.config["dim"], dim)
        self.rank = nn.Parameter(torch.randn(1, COUNT, dim) * .02)  # บอกว่าเป็นบรรทัดที่ใหญ่อันดับเท่าไร
        self.title = nn.Linear(reader.config["classes"], classes)
        self.words = nn.Linear(reader.config["words"], classes)
        for m in self.modules():
            if isinstance(m, nn.Linear):
                nn.init.trunc_normal_(m.weight, std=0.02)
                nn.init.zeros_(m.bias)
        self.reader = reader.requires_grad_(False)  # ฝึกมาก่อนแล้วใน train_reader.py จึงไม่ปรับต่อ

    def tokens(self, x):  # x: (จำนวนภาพ, 3, สูง, กว้าง) ค่าประมาณ -1 ถึง 1
        b, c, h, w = x.shape
        p = self.patch
        x = (x - x.mean((1, 2, 3), keepdim=True)) / (x.std((1, 2, 3), keepdim=True) + 1e-3)  # ปรับแสงของทั้งภาพ
        x = x.reshape(b, c, h // p, p, w // p, p).permute(0, 2, 4, 3, 5, 1).reshape(b, -1, p * p * c)
        rgb = x.reshape(b, x.shape[1], p * p, c)
        x = self.embed(x) + self.stats(torch.cat([rgb.mean(2), rgb.std(2)], 2)) + self.pos
        if self.training and self.keep < 1:  # patch dropout: ตอนเทรนสุ่มซ่อนบางช่อง เร็วขึ้นและท่องจำได้ยากขึ้น
            n = x.shape[1]
            idx = torch.rand(b, n, device=x.device).argsort(1)[:, :int(n * self.keep)]
            x = x.gather(1, idx[..., None].expand(-1, -1, x.shape[2]))
        return x

    def forward(self, page, lines):
        """lines: (จำนวนภาพ, COUNT, 32, 160) ค่า 0 ถึง 1"""
        s = self.reader.summary(lines.flatten(0, 1)).unflatten(0, lines.shape[:2])
        return self.classify(page, s, (lines.amax((2, 3)) > 0).to(s.dtype)[..., None])

    def classify(self, page, s, found):
        """s: สรุปของแต่ละบรรทัดจาก reader.summary, found: 0 คือบรรทัดว่างหรือถูกซ่อน (จำนวนภาพ, COUNT, 1)"""
        title = (self.reader.out(s).softmax(2) * found).amax(1)  # คะแนนสูงสุดของชื่อแต่ละแบบ
        words = (self.reader.words(s).log_softmax(2).clamp(min=-4) * found).sum(1) / found.sum(1).clamp(min=1).sqrt()  # คำในเนื้อหารวมกันทุกบรรทัด
        x = torch.cat([self.tokens(page), self.line(s) * found + self.rank], 1)
        for block in self.blocks:
            x = block(x)
        return self.head(self.norm(x.mean(1))) + self.title(title) + self.words(words)
