"""เทรน SVM + HOG, Random Forest + HOG และ LightGBM + HOG
ใช้: python train_classic.py <โฟลเดอร์จาก prepare.py และ prepare_lines.py> <โฟลเดอร์เก็บโมเดล> [--models svm_hog rf_hog lgbm_hog]

แต่ละโมเดลมี 3 ส่วน ใช้วิธีเดียวกันทุกส่วน (SVM ล้วน Random Forest ล้วน หรือ LightGBM ล้วน)
1. ตัวอ่านชื่อเอกสาร เรียนจาก HOG ของบรรทัดบนหัวกระดาษที่รู้ตำแหน่งชื่อ
2. ตัวอ่านคำในเนื้อหา เรียนว่าแต่ละบรรทัดมักอยู่ในเอกสารประเภทใด ช่วยเมื่อมองไม่เห็นชื่อเอกสาร
3. ตัวจำแนกประเภท เรียนจาก HOG ของทั้งหน้า ต่อด้วยคะแนนจากส่วนที่ 1 และ 2
ภาพเทรนมีทั้งภาพเดิมและภาพที่สุ่มปรับ เหมือนที่ ViT ได้เรียน"""
import argparse
import time
from pathlib import Path

import joblib
import numpy as np
from joblib import Parallel, delayed
from joblib.externals.loky import get_reusable_executor
from lightgbm import LGBMClassifier
from scipy.optimize import minimize_scalar
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import make_column_transformer
from sklearn.decomposition import PCA
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import make_pipeline, make_union
from sklearn.svm import SVC

from common import CLASSES
from hog_features import HOG_CONFIG, TITLE_SCALE, SureBoost, SureSVM, join, line_hog, title_scores, word_scores

WORD_LINES = {"svm_hog": 30000, "rf_hog": 140000, "lgbm_hog": 200000}  # จำนวนบรรทัดที่ตัวอ่านคำแต่ละตัวเรียน SVM ช้าลงเร็วมากเมื่อภาพเยอะ ส่วน Random Forest ใช้หน่วยความจำมากที่สุด


TITLE_LINES = {"svm_hog": 25000, "rf_hog": 80000, "lgbm_hog": 80000}  # จำนวนชื่อเอกสารที่ตัวอ่านชื่อเรียน มากกว่านี้หน่วยความจำ 16 GB ไม่พอ


def pca(n):
    return PCA(n, svd_solver="randomized", random_state=0)


def forest(trees, leaf):
    return RandomForestClassifier(trees, max_features="sqrt", min_samples_leaf=leaf, n_jobs=-1, random_state=0)


def boost(trees, rate, leaves, least, **more):
    """LightGBM ต้นไม้แต่ละต้นแก้ข้อผิดพลาดของต้นก่อนหน้า ต่างจาก Random Forest ที่ทุกต้นโหวตแยกกัน"""
    options = dict(subsample=.7, subsample_freq=1, colsample_bytree=.5, reg_lambda=5, max_bin=127) | more
    return LGBMClassifier(n_estimators=trees, learning_rate=rate, num_leaves=leaves, min_child_samples=least, n_jobs=4, random_state=0, verbose=-1, **options)


def sure(model, cv):
    """ปรับให้ค่าความมั่นใจของ SVM ตรงกับโอกาสถูกจริง"""
    return CalibratedClassifierCV(model, method="temperature", cv=cv, ensemble=False, n_jobs=-1)


def squeeze(width):
    """ย่อ HOG ก่อนเข้า Random Forest ต้นไม้แต่ละกิ่งดูตัวเลขได้ทีละตัว จึงต้องรวมข้อมูลไว้ในไม่กี่ตัวก่อน
    PCA หาทิศที่ภาพต่างกันมาก ส่วน LDA หาทิศที่แยกประเภทเอกสารได้ดี คะแนนจากตัวหนังสือท้ายแถวผ่านไปตรง ๆ"""
    page = make_pipeline(pca(300), make_union(LinearDiscriminantAnalysis(), make_column_transformer(("passthrough", slice(0, 40)))))
    return make_column_transformer((page, slice(0, width)), ("passthrough", slice(width, None)))


def reader_model(name):
    if name == "svm_hog":
        return sure(make_pipeline(pca(80), SVC(C=10, gamma="scale")), 3)
    if name == "lgbm_hog":
        return make_pipeline(make_union(LinearDiscriminantAnalysis(), pca(60)), boost(200, .08, 15, 50))
    return make_pipeline(make_union(LinearDiscriminantAnalysis(), pca(60)), forest(100, 5))


def words_model(name):
    if name == "svm_hog":
        return sure(make_pipeline(pca(80), SVC(C=2, gamma="scale", cache_size=2000)), 3)
    if name == "lgbm_hog":
        return make_pipeline(make_union(LinearDiscriminantAnalysis(), pca(60)), boost(200, .05, 31, 200))
    return make_pipeline(make_union(LinearDiscriminantAnalysis(), pca(60)), forest(100, 80))


def page_model(name, width):
    if name == "svm_hog":
        return make_pipeline(pca(200), SVC(C=PAGE_C, gamma="scale", cache_size=1500, decision_function_shape="ovo"))
    if name == "lgbm_hog":  # ใช้ HOG ตรง ๆ ดีกว่าย่อก่อน (เลือกจากชุด val)
        return boost(1200, .1, 15, 200, colsample_bytree=.1, max_bin=63, extra_trees=True, reg_lambda=20)
    return make_pipeline(squeeze(width), forest(200, PAGE_LEAF))


PAGE_C, PAGE_LEAF = 2, 10  # เลือกจากชุด val ให้จำภาพฝึกน้อยลงโดยคะแนนภาพใหม่ไม่ลด


def small(model):
    """ปัดตัวเลขใน support vector เป็น 32 บิต ไฟล์เล็กลงครึ่งหนึ่ง คำตอบไม่เปลี่ยน และให้ Random Forest กับ LightGBM ทำงานคอร์เดียวตอนใช้งาน"""
    if isinstance(model, (RandomForestClassifier, LGBMClassifier)):
        model.n_jobs = 1
    elif isinstance(model, SVC):
        for k in ("support_vectors_", "_dual_coef_", "dual_coef_"):
            setattr(model, k, getattr(model, k).astype(np.float32).astype(np.float64))
    elif isinstance(model, CalibratedClassifierCV):
        model.estimator = None
        for c in model.calibrated_classifiers_:
            small(c.estimator)
    elif hasattr(model, "steps"):
        for _, m in model.steps:
            small(m)
    return model


def line_hogs(lines, file=None):
    """HOG ของทุกบรรทัด (ภาพ, บรรทัด, HOG) เก็บเป็นไฟล์ไว้ใช้ซ้ำ"""
    if file is None or not file.exists():
        flat = lines.reshape(-1, *lines.shape[-2:])
        with_part = lambda i: np.stack([line_hog(v) for v in flat[i:i + 2000]]).astype(np.float16)
        x = np.concatenate(Parallel(-1)(delayed(with_part)(i) for i in range(0, len(flat), 2000))).reshape(*lines.shape[:-2], -1)
        if file is None:
            return x.astype(np.float32)
        np.save(file, x)
    return np.load(file, mmap_mode="r")


def apply(score, model, hogs, empty, rows=None, step=250, name=None):
    """ให้คะแนนเฉพาะแถวที่เลือก แต่ละคอร์อ่าน HOG จากไฟล์ทีละส่วน จึงไม่ต้องโหลดทั้งหมดเข้าหน่วยความจำ
    Random Forest มีขนาดใหญ่ ถ้าทำสำเนาให้ทุกคอร์หน่วยความจำจะเต็ม จึงใช้โมเดลตัวเดียวร่วมกัน"""
    rows = np.arange(len(hogs)) if rows is None else rows
    part = lambda r: score(model, np.asarray(hogs[r], np.float32), empty[r])
    out = np.concatenate(Parallel(-1, prefer="threads" if name == "rf_hog" else None)(delayed(part)(rows[i:i + step]) for i in range(0, len(rows), step)))
    get_reusable_executor().shutdown()  # คืนหน่วยความจำของคอร์ช่วยก่อนเทรนส่วนถัดไป
    return out


def fit_reader(name, data):
    d, t = np.load(data / "lines.npz"), time.time()
    n, g, y = int(d["train"]), np.random.default_rng(0), d["y"]
    titles, rest = np.flatnonzero(y[:n] > 0), np.flatnonzero(y[:n] == 0)
    titles = np.sort(g.permutation(titles)[:TITLE_LINES[name]])
    use, x = np.concatenate([titles, g.permutation(rest)[:len(titles)]]), d["x"]
    seen, held = x[use], x[n:].copy()
    del x
    model = reader_model(name).fit(line_hogs(seen), y[use])
    ok, hy = model.predict(line_hogs(held)) == y[n:], y[n:]
    print(f"{name} titles {ok[hy > 0].mean():.3f} other lines {ok[hy == 0].mean():.3f} time {time.time() - t:.0f}s", flush=True)
    return small(model)


def fit_words(name, hogs, empty, y):
    """แบ่งเอกสารเป็นสองครึ่ง ตัวอ่านคำของครึ่งหนึ่งให้คะแนนอีกครึ่งหนึ่ง คะแนนที่ตัวจำแนกได้เรียนจึงมาจากเอกสารที่ตัวอ่านไม่เคยเห็น
    hogs และ empty มีสองชุด คือภาพขนาดเดิมและภาพเล็กของเอกสารเดียวกัน"""
    t, g = time.time(), np.random.default_rng(0)
    half, out, models = g.permutation(len(y)) % 2, [np.zeros((len(y), 2 * len(CLASSES)), np.float32) for _ in hogs], []
    for h in (0, 1):
        mine, other, each = np.flatnonzero(half == h), np.flatnonzero(half != h), WORD_LINES[name] // len(hogs)
        x, labels = np.empty((each * len(hogs), hogs[0].shape[-1]), np.float32), []
        for k in range(len(hogs)):
            doc, line = np.nonzero(~empty[k][mine])
            pick = np.sort(g.permutation(len(doc))[:each])
            doc, line = mine[doc[pick]], line[pick]
            for i in range(0, each, 5000):
                x[k * each + i:k * each + min(i + 5000, each)] = hogs[k][doc[i:i + 5000], line[i:i + 5000]]
            labels.append(y[doc])
        models.append(small(words_model(name).fit(x, np.concatenate(labels))))
        del x
        for k in range(len(hogs)):
            out[k][other] = apply(word_scores, [models[-1]], hogs[k], empty[k], other, name=name)
    print(f"{name} type from words alone {[round(float((v[:, :len(CLASSES)].argmax(1) == y).mean()), 3) for v in out]} time {time.time() - t:.0f}s", flush=True)
    return models, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("out")
    ap.add_argument("--models", nargs="+", default=["svm_hog", "rf_hog", "lgbm_hog"])
    args = ap.parse_args()
    data, out = Path(args.data), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    y, vy = np.load(data / "train_y.npy"), np.load(data / "val_y.npy")
    # ทุกอย่างมีสองชุด คือภาพขนาดเดิมและภาพเล็ก
    sizes = ("", "small_")
    pages, vpages = ([np.load(data / f"{split}_{size}hog.npy") for size in sizes] for split in ("train", "val"))
    width = pages[0].shape[-1]
    hogs, empty, vhogs, vempty = [], [], [], []
    for split, h, e in (("train", hogs, empty), ("val", vhogs, vempty)):
        for size in sizes:
            lines = np.load(data / f"{split}_{size}lines.npy", mmap_mode="r")
            e.append(np.stack([~v.any((1, 2)) for v in lines]))
            h.append(line_hogs(lines, data / f"{split}_{size}line_hog.npy"))
    ty = np.concatenate([np.repeat(y, p.shape[1]) for p in pages])
    for name in args.models:
        saved = data / f"{name}_text.joblib"  # สองส่วนแรกใช้เวลานาน เก็บไว้จะได้ลองค่าของส่วนที่ 3 ซ้ำได้เร็ว
        if not saved.exists():
            reader = fit_reader(name, data)
            words, seen = fit_words(name, hogs, empty, y)
            joblib.dump((reader, words, [np.hstack([apply(title_scores, reader, h, e, name=name), s]) for h, e, s in zip(hogs, empty, seen)],
                         [np.hstack([apply(title_scores, reader, h, e, name=name), apply(word_scores, words, h, e, name=name)]) for h, e in zip(vhogs, vempty)]), saved)
        reader, words, text, vtext = joblib.load(saved)
        t, model = time.time(), page_model(name, width)
        model.fit(np.concatenate([join(p.reshape(-1, width), np.repeat(s, p.shape[1], 0), TITLE_SCALE) for p, s in zip(pages, text)]), ty)
        small(model)

        def parts(f):  # (ขนาดภาพ, ภาพกระดาษหรือภาพเต็ม, ภาพ, ประเภท)
            jobs = [(k, v, i) for k in range(2) for v in range(2) for i in range(0, len(vy), 250)]
            res = Parallel(-1)(delayed(lambda k, v, i: f(join(vpages[k][i:i + 250, v], vtext[k][i:i + 250], TITLE_SCALE)))(*j) for j in jobs)
            return np.concatenate(res).reshape(2, 2, len(vy), -1)
        if name != "rf_hog":
            model = SureSVM(model) if name == "svm_hog" else SureBoost(model)
            margins = parts(model.margins)

            def loss(heat):
                model.heat = heat
                p = np.stack([model.chance(m) for m in margins.reshape(-1, *margins.shape[2:])]).reshape(margins.shape).mean(1)
                return -np.log(p[:, range(len(vy)), vy] + 1e-12).mean()
            model.heat = float(minimize_scalar(loss, bounds=(.01, 2 if name == "svm_hog" else 10), method="bounded").x)
        ok = (parts(model.predict_proba).sum(1).argmax(-1) == vy).mean(1)  # เฉลี่ยภาพกระดาษกับภาพเต็ม
        joblib.dump({"model": model, "reader": reader, "words": words, "hog": HOG_CONFIG, "title_scale": TITLE_SCALE, "val": float(ok.mean())}, out / f"{name}.joblib", compress=("xz", 9 if name == "rf_hog" else 3))  # ไฟล์ใน GitHub ต้องไม่เกิน 100 MB
        print(f"{name} images {len(ty)} val {ok[0]:.4f} small images {ok[1]:.4f} time {time.time() - t:.0f}s size {(out / f'{name}.joblib').stat().st_size / 1e6:.0f} MB", flush=True)


if __name__ == "__main__":
    main()
