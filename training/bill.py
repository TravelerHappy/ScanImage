"""ตัวบอกชนิดบิลที่ทั้ง 3 โมเดลใช้ร่วมกัน: ดูจากบรรทัดตัวหนังสือว่าเป็นบิลค่าไฟฟ้า บิลค่าน้ำประปา หรือไม่ใช่ทั้งสองอย่าง
ใช้ตัวอ่านบรรทัด (reader.py) แล้วต่อด้วย transformer อีก 1 ชั้น เขียนเองทั้งหมด ไม่มี convolution"""
import torch
from torch import nn

from reader import Reader

KINDS = ["", "power", "water"]


class BillReader(nn.Module):
    def __init__(self, dim=96, heads=4):
        super().__init__()
        from vit import Block
        self.config = dict(dim=dim, heads=heads)
        self.reader = Reader().requires_grad_(False)
        self.line = nn.Linear(self.reader.config["dim"], dim)
        self.block, self.norm, self.out = Block(dim, heads, .1), nn.LayerNorm(dim), nn.Linear(dim, len(KINDS))

    def forward(self, lines):
        """lines: (จำนวนภาพ, COUNT, 32, 160) ค่า 0 ถึง 1"""
        s = self.reader.summary(lines.flatten(0, 1)).unflatten(0, lines.shape[:2])
        return self.classify(s, (lines.amax((2, 3)) > 0).to(s.dtype)[..., None])

    def classify(self, s, found):
        """คำที่ชัดที่สุดของแต่ละชนิดเป็นคนตัดสิน เพราะคำว่า "ไฟฟ้า" มักอยู่แค่บางบรรทัด บรรทัดว่างไม่นับ"""
        x = self.out(self.norm(self.block(self.line(s) * found)))
        return (x * found - 100 * (1 - found)).amax(1)
