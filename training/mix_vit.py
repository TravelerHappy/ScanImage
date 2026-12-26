"""เฉลี่ยน้ำหนักของ ViT สองรุ่นที่เทรนต่อกันมา ได้โมเดลเดียวขนาดเท่าเดิม ใช้เวลาตอบเท่าเดิม
ใช้: python mix_vit.py <vit.pt รุ่นก่อน> <vit.pt รุ่นใหม่> <vit.pt ผลลัพธ์>
ใช้ได้เฉพาะเมื่อรุ่นใหม่เริ่มเทรนจากรุ่นก่อน (train_vit.py --start) เลือกว่าจะใช้หรือไม่ด้วยชุด val เท่านั้น"""
import sys

import torch


def main(before, after, out):
    a, b = (torch.load(f, weights_only=True) for f in (before, after))
    if a["config"] != b["config"]:
        sys.exit("สองรุ่นมีโครงสร้างไม่เหมือนกัน จึงเฉลี่ยไม่ได้")
    b["state"] = {k: (a["state"][k] + v) / 2 if v.is_floating_point() else v for k, v in b["state"].items()}
    torch.save(b, out)


if __name__ == "__main__":
    main(*sys.argv[1:4])
