"""แปลง ViT ที่เทรนแล้วเป็น ONNX เพื่อให้เว็บใช้ onnxruntime ได้โดยไม่ต้องติดตั้ง PyTorch
ใช้: python export_onnx.py <โฟลเดอร์ที่มี vit.pt, orient.pt, finder.pt หรือ bill.pt> <โฟลเดอร์ปลายทาง>"""
import sys
from pathlib import Path

import numpy as np
import onnx
import onnxruntime
import torch

from finder import SIZE, Finder
from lines import COUNT, LINE_H, LINE_W
from bill import BillReader
from reader import Reader
from vit import PAGE, ViT


def export(source, target, kind):
    c = torch.load(source, weights_only=True, map_location="cpu")
    model = kind(**c["config"])
    model.load_state_dict(c["state"])
    model.eval()
    if kind is ViT:
        inputs = {"page": torch.rand(1, 3, *PAGE) * 2 - 1, "lines": torch.rand(1, COUNT, LINE_H, LINE_W)}
    elif kind is BillReader:
        inputs = {"lines": torch.rand(1, COUNT, LINE_H, LINE_W)}
    elif kind is Finder:
        inputs = {"image": torch.rand(1, SIZE, SIZE, 3)}
    else:  # ตัวดูทิศ รับทุกบรรทัดจากทั้ง 4 ทิศพร้อมกัน
        inputs = {"lines": torch.rand(4 * COUNT, LINE_H, LINE_W)}
    torch.onnx.export(model, tuple(inputs.values()), str(target), input_names=list(inputs), output_names=["logits"], dynamo=True, external_data=False)
    ops = {n.op_type for n in onnx.load(str(target)).graph.node}
    assert not any("Conv" in o for o in ops), ops
    got = onnxruntime.InferenceSession(str(target), providers=["CPUExecutionProvider"]).run(None, {k: v.numpy() for k, v in inputs.items()})[0]
    diff = np.abs(got - model(*inputs.values()).detach().numpy()).max()
    assert diff < 1e-3, diff
    print(f"{target.name}: epoch {c.get('epoch', '-')} val {c.get('val', '-')}  max difference {diff:.1e}  no Conv operator")


if __name__ == "__main__":
    for name, kind in (("vit", ViT), ("bill", BillReader), ("orient", Reader), ("finder", Finder)):
        if (Path(sys.argv[1]) / f"{name}.pt").exists():
            export(Path(sys.argv[1]) / f"{name}.pt", Path(sys.argv[2]) / f"{name}.onnx", kind)
