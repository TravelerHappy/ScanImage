"""ย่อ svm_hog.joblib และ rf_hog.joblib ที่ train_classic.py สร้าง ให้เป็น .npz ที่เว็บใช้ (ดู compact.py) ทำทุกครั้งที่เทรนใหม่
ตรวจด้วยข้อมูลสุ่มว่าคำตอบเท่ากับโมเดลเดิม ถ้าไม่เท่าจะหยุดและไม่บันทึก
ใช้: python pack.py <โฟลเดอร์ที่มี .joblib> <โฟลเดอร์ปลายทาง> [svm_hog] [rf_hog]"""
import sys
from pathlib import Path

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.decomposition import PCA

import compact
from hog_features import SureSVM


def shift(model, i):
    if isinstance(model, PCA):
        matrix = model.components_.T
        return {f"matrix{i}": matrix, f"before{i}": np.float32(0), f"after{i}": model.mean_.reshape(1, -1) @ matrix}
    return {f"matrix{i}": model.scalings_[:, :model._max_components], f"before{i}": model.xbar_, f"after{i}": np.float32(0)}  # LDA


def smallest(values):
    """ชนิดข้อมูลที่เล็กที่สุดที่ค่าไม่เปลี่ยน ถ้าไม่มีให้ใช้ float32 ซึ่งต่างจากเดิมไม่ถึง 1 ในสิบล้าน"""
    small = values.astype(np.float16)
    return small if (small == values).all() else values.astype(np.float32)


def forest(model):
    trees = [e.tree_ for e in model.estimators_]
    left, right = np.concatenate([t.children_left for t in trees]), np.concatenate([t.children_right for t in trees])
    sizes = np.array([t.node_count for t in trees])
    here = np.concatenate([np.arange(n) for n in sizes])
    inside, threshold = left >= 0, np.concatenate([t.threshold for t in trees])
    assert (left[inside] == here[inside] + 1).all() and model.n_features_in_ <= 256
    low = threshold.astype(np.float32)
    low = np.where(low > threshold, np.nextafter(low, np.float32(-np.inf)), low)  # ข้อมูลเป็น float32 การเทียบ <= กับค่าที่ปัดลงจึงได้ผลเดิมเสมอ
    return {"feature": np.where(inside, np.concatenate([t.feature for t in trees]), 0).astype(np.uint8), "threshold": np.where(inside, low, 0).astype(np.float32),
            "jump": np.where(inside, right - here, 0).astype(np.int32), "roots": np.r_[0, np.cumsum(sizes)[:-1]].astype(np.int32),
            "values": smallest(np.concatenate([t.value[t.children_left < 0, 0] for t in trees]))}


def svm(model):
    return {"vectors": smallest(model.support_vectors_), "coef": smallest(model._dual_coef_), "counts": model._n_support, "bias": model._intercept_, "gamma": np.float64(model._gamma)}


def part(model):
    if isinstance(model, SureSVM):
        (_, first), (_, last) = model.model.steps
        return {**shift(first, 0), **svm(last), "heat": np.float64(model.heat)}
    if isinstance(model, CalibratedClassifierCV):
        (one,) = model.calibrated_classifiers_
        (_, first), (_, last) = one.estimator.steps
        return {**shift(first, 0), **svm(last), "beta": np.float64(one.calibrators[0].beta_)}
    (_, first), (_, last) = model.steps
    if hasattr(first, "transformer_list"):  # ตัวอ่านบรรทัดของ Random Forest: LDA ต่อด้วย PCA
        return {**{k: v for i, (_, m) in enumerate(first.transformer_list) for k, v in shift(m, i).items()}, **forest(last)}
    (_, page, where), _ = first.transformers_  # ตัวจำแนกของ Random Forest ดู squeeze ใน train_classic.py
    (_, pca), (_, both) = page.steps
    lda, some = (m for _, m in both.transformer_list)
    return {**shift(pca, 0), **shift(lda, 1), "width": np.int64(where.stop), "keep": np.int64(some.transformers_[0][2].stop), **forest(last)}


def main(source, target, *names):
    for name in names or ("svm_hog", "rf_hog"):
        c = joblib.load(Path(source) / f"{name}.joblib")
        whole = {"model": c["model"], "reader": c["reader"], "words0": c["words"][0], "words1": c["words"][1]}
        a = {"hog_size": np.int64(c["hog"]["size"]), "hog_cell": np.int64(c["hog"]["cell"]), "title_scale": np.float64(c["title_scale"])}
        g = np.random.default_rng(0)
        for p, model in whole.items():
            packed = part(model)
            width = getattr(model, "n_features_in_", None) or model.model.n_features_in_
            x = (g.random((200, width)) ** 3 * .4).astype(np.float32)  # ช่วงค่าใกล้เคียง HOG จริง
            apart = np.abs(compact.Part(packed).predict_proba(x) - model.predict_proba(x)).max()
            assert apart < 1e-4, f"{name} {p}: ต่างจากเดิม {apart}"
            print(f"{name} {p}: ต่างจากเดิมไม่เกิน {apart:.1e}", flush=True)
            a.update({f"{p}/{k}": v for k, v in packed.items()})
        file = Path(target) / f"{name}.npz"
        np.savez_compressed(file, **a)
        print(f"{file.name}: {file.stat().st_size / 1e6:.0f} MB ในหน่วยความจำ {sum(v.nbytes for v in a.values()) / 1e6:.0f} MB", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
