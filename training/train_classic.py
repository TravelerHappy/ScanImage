"""เทรน SVM + HOG และ Random Forest + HOG
ใช้: python train_classic.py <โฟลเดอร์จาก prepare.py และ prepare_lines.py> <โฟลเดอร์เก็บโมเดล> [--share 1.0]

แต่ละโมเดลมี 2 ขั้น ใช้วิธีเดียวกันทั้งสองขั้น (SVM ล้วน หรือ Random Forest ล้วน)
1. ตัวอ่านชื่อเอกสาร เรียนจาก HOG ของแต่ละบรรทัด
2. ตัวจำแนกประเภท เรียนจาก HOG ของทั้งหน้า ต่อด้วยคะแนนจากขั้นที่ 1
ภาพเทรนมีทั้งภาพเดิมและภาพที่สุ่มปรับ เหมือนที่ ViT ได้เรียน"""
import argparse
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import joblib
import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import make_column_transformer
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
from sklearn.multiclass import OneVsRestClassifier
from sklearn.pipeline import make_pipeline, make_union
from sklearn.svm import SVC

from common import CLASSES
from hog_features import HOG_CONFIG, TITLE_SCALE, join, line_hog, title_scores


def line_hogs(lines):
    flat = lines.reshape(-1, *lines.shape[-2:])
    with ProcessPoolExecutor() as pool:
        return np.stack(list(pool.map(line_hog, flat, chunksize=256)))


def forest(trees, leaf):
    return RandomForestClassifier(trees, max_features="sqrt", min_samples_leaf=leaf, n_jobs=-1, random_state=0)


def squeeze(width):
    """ย่อ HOG ก่อนเข้า Random Forest ต้นไม้แต่ละกิ่งดูตัวเลขได้ทีละตัว จึงต้องรวมข้อมูลไว้ในไม่กี่ตัวก่อน
    PCA หาทิศที่ภาพต่างกันมาก ส่วน LDA หาทิศที่แยกประเภทเอกสารได้ดี คะแนนชื่อเอกสารท้ายแถวผ่านไปตรง ๆ"""
    page = make_pipeline(PCA(300, svd_solver="randomized", random_state=0),
                         make_union(LinearDiscriminantAnalysis(), make_column_transformer(("passthrough", slice(0, 40)))))
    return make_column_transformer((page, slice(0, width)), ("passthrough", slice(width, None)))


def fit_readers(data):
    d = np.load(data / "lines.npz")
    n, g = int(d["train"]), np.random.default_rng(0)
    y = d["y"][:n]
    titles, rest = np.flatnonzero(y > 0), np.flatnonzero(y == 0)
    use = np.concatenate([titles, g.permutation(rest)[:len(titles)]])
    x, held = line_hogs(d["x"][use]), np.arange(n, len(d["y"]))
    hx, hy = line_hogs(d["x"][held]), d["y"][held]
    svm = CalibratedClassifierCV(make_pipeline(PCA(80, svd_solver="randomized", random_state=0), SVC(C=10, gamma="scale")), method="temperature", cv=3, ensemble=False)
    readers = {"svm_hog": svm, "rf_hog": make_pipeline(LinearDiscriminantAnalysis(), forest(200, 5))}
    for name, m in readers.items():
        t = time.time()
        ok = m.fit(x, y[use]).predict(hx) == hy
        print(f"{name} reader: titles {ok[hy > 0].mean():.3f} others {ok[hy == 0].mean():.3f} time {time.time() - t:.0f}s", flush=True)
    return readers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("out")
    ap.add_argument("--models", nargs="+", default=["svm_hog", "rf_hog"])
    ap.add_argument("--share", type=float, default=1.)
    args = ap.parse_args()
    data, out = Path(args.data), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    from train_vit import subset
    y, vy = np.load(data / "train_y.npy"), np.load(data / "val_y.npy")
    chosen = subset(y, args.share)
    hogs, vx = np.load(data / "train_hog.npy", mmap_mode="r")[chosen], np.load(data / "val_hog.npy")
    copies = hogs.shape[1]
    x, group, ty = hogs.reshape(-1, hogs.shape[-1]), np.repeat(np.arange(len(chosen)), copies), np.repeat(y[chosen], copies)
    lines, vlines = np.load(data / "train_lines.npy")[chosen], np.load(data / "val_lines.npy")
    readers_file = data / "readers.joblib"
    readers = joblib.load(readers_file) if readers_file.exists() else fit_readers(data)
    joblib.dump(readers, readers_file)
    # คำตอบของภาพเดิมกับภาพที่ปรับจากภาพนั้นต้องอยู่กลุ่มเดียวกันตอนปรับความมั่นใจ
    folds = list(GroupKFold(3).split(x, ty, group))
    text = [(line_hogs(v).reshape(*v.shape[:2], -1), v.max((2, 3)) == 0) for v in (lines, vlines)]
    models = {
        "svm_hog": CalibratedClassifierCV(make_pipeline(PCA(200, svd_solver="randomized", random_state=0), OneVsRestClassifier(SVC(C=10, gamma="scale"), n_jobs=-1)),
                                          method="temperature", cv=folds, ensemble=False),
        "rf_hog": make_pipeline(squeeze(x.shape[1]), forest(300, 3))}
    for name, model in ((k, models[k]) for k in args.models):
        t, reader = time.time(), readers[name]
        a, b = (title_scores(reader, *v) for v in text)
        model.fit(join(x, np.repeat(a, copies, 0), TITLE_SCALE), ty)
        p = sum(model.predict_proba(join(vx[:, v], b, TITLE_SCALE)) for v in range(vx.shape[1]))  # เฉลี่ยภาพกระดาษกับภาพเต็ม
        acc = (p.argmax(1) == vy).mean()
        print(f"{name} share {args.share} images {len(x)} val {acc:.4f} time {time.time() - t:.0f}s", flush=True)
        for m in (model, reader):
            if "randomforestclassifier__n_jobs" in m.get_params():
                m.set_params(randomforestclassifier__n_jobs=1)
        joblib.dump({"model": model, "reader": reader, "hog": HOG_CONFIG, "title_scale": TITLE_SCALE, "val": float(acc)}, out / f"{name}.joblib", compress=3)


if __name__ == "__main__":
    main()
