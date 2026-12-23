"""แปลง ViT ที่เทรนแล้วเป็น ONNX เพื่อให้เว็บใช้ onnxruntime ได้โดยไม่ต้องติดตั้ง PyTorch
ใช้: python export_onnx.py <โฟลเดอร์ที่มี vit.pt> <โฟลเดอร์ปลายทาง>"""
import sys
from pathlib import Path

import numpy as np
import onnxruntime
import torch

from vit import ViT


def main(src, dst):
    c = torch.load(Path(src) / "vit.pt", weights_only=True, map_location="cpu")
    model = ViT(**c["config"])
    model.load_state_dict(c["state"])
    model.eval()
    size = c["config"]["size"]
    x = torch.rand(1, 3, size, size) * 2 - 1
    path = Path(dst) / "vit.onnx"
    torch.onnx.export(model, (x,), str(path), input_names=["image"], output_names=["logits"], dynamo=True, external_data=False)
    ops = {n.op_type for n in __import__("onnx").load(str(path)).graph.node}
    assert not any("Conv" in o for o in ops), ops
    got = onnxruntime.InferenceSession(str(path), providers=["CPUExecutionProvider"]).run(None, {"image": x.numpy()})[0]
    diff = np.abs(got - model(x).detach().numpy()).max()
    assert diff < 1e-3, diff
    print(f"epoch {c['epoch']} val {c['val']:.3f}  max difference {diff:.1e}  no Conv operator")


if __name__ == "__main__":
    main(*sys.argv[1:3])
