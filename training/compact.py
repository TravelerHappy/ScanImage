"""SVM และ Random Forest ฉบับย่อสำหรับเว็บ ใช้แค่ numpy ไม่ต้องติดตั้ง scikit-learn
เก็บเฉพาะตัวเลขที่ใช้ตอนตอบ ในชนิดข้อมูลที่เล็กที่สุดโดยค่าไม่เปลี่ยน คำตอบจึงเท่ากับโมเดลที่เทรนไว้ (pack.py สร้างไฟล์และตรวจเรื่องนี้ให้)

ไฟล์ .npz เป็นตัวเลขล้วน เปิดแบบไม่รับ pickle จึงซ่อนโค้ดไม่ได้เหมือน .joblib"""
import numpy as np


def softmax(z):
    e = np.exp(z - z.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)


class Shift:
    """PCA หรือ LDA: คูณเมทริกซ์แล้วเลื่อนจุดศูนย์กลาง ลำดับการลบเหมือน scikit-learn ตัวเลขจึงปัดเศษเหมือนกัน"""
    def __init__(self, matrix, before, after):
        self.matrix, self.before, self.after = matrix, before, after

    def __call__(self, x):
        return (x - self.before) @ self.matrix - self.after


class Forest:
    """ต้นไม้ทุกต้นต่อกันเป็นตารางเดียว ทุกภาพเดินลงทุกต้นไปพร้อมกัน ต้นไม้ที่ i เริ่มที่แถว roots[i]
    กิ่งซ้ายอยู่แถวถัดไปเสมอ จึงเก็บแค่ว่ากิ่งขวาอยู่ห่างไปกี่แถว (jump) ถ้าเป็น 0 คือปลายกิ่ง ซึ่งเรียงตรงกับแถวของ values
    ในหน่วยความจำ right คือแถวของกิ่งขวา หรือถ้าติดลบคือลำดับของปลายกิ่ง"""
    def __init__(self, feature, threshold, jump, roots, values):
        self.feature, self.threshold, self.roots, self.values = feature, threshold, roots, values
        self.right = jump + np.arange(len(jump), dtype=np.int32)
        ends = np.flatnonzero(jump == 0)
        self.right[ends] = -1 - np.arange(len(ends), dtype=np.int32)

    def __call__(self, x):
        x = np.asarray(x, np.float32)
        at = np.repeat(self.roots[None], len(x), 0).ravel()
        row = np.repeat(np.arange(len(x)), len(self.roots))
        going = np.arange(len(at))
        while len(going):
            node = at[going]
            right = self.right[node]
            inside = right >= 0
            going, node, right = going[inside], node[inside], right[inside]
            at[going] = np.where(x[row[going], self.feature[node]] <= self.threshold[node], node + 1, right)
        return self.values[-1 - self.right[at]].astype(np.float64).reshape(len(x), len(self.roots), -1).mean(1)


class Svm:
    """SVM แบบ RBF คืนคะแนนของทุกคู่ประเภท (0 กับ 1, 0 กับ 2, ...) สูตรเดียวกับ scikit-learn แต่คูณเมทริกซ์ทีเดียว"""
    def __init__(self, vectors, coef, counts, bias, gamma):
        self.vectors, self.coef, self.bias, self.gamma = vectors.astype(np.float32), coef, bias, float(gamma)
        self.length = np.concatenate([np.square(vectors[i:i + 5000].astype(np.float64)).sum(1) for i in range(0, len(vectors), 5000)])
        self.ends, self.n = np.r_[0, np.cumsum(counts)], len(counts)

    def __call__(self, x):
        cross = np.asarray(x, np.float32) @ self.vectors.T
        near = np.exp(-self.gamma * np.maximum(np.square(x.astype(np.float64)).sum(1)[:, None] + self.length - 2. * cross, 0))
        part = [near[:, a:b] @ self.coef[:, a:b].T for a, b in zip(self.ends[:-1], self.ends[1:])]  # ประเภทละชุด (ภาพ, คู่แข่ง)
        return np.stack([part[i][:, j - 1] + part[j][:, i] for i in range(self.n) for j in range(i + 1, self.n)], 1) + self.bias


def one_against_rest(pairs, n):
    """คะแนนรายคู่ -> คะแนนรายประเภท: นับจำนวนคู่ที่ชนะ แล้วใช้ระยะห่างจากเส้นแบ่งตัดสินเมื่อชนะเท่ากัน (สูตรของ scikit-learn)"""
    votes, total = np.zeros((len(pairs), n)), np.zeros((len(pairs), n))
    for k, (i, j) in enumerate((i, j) for i in range(n) for j in range(i + 1, n)):
        total[:, i] += pairs[:, k]
        total[:, j] -= pairs[:, k]
        first = pairs[:, k] >= 0
        votes[first, i] += 1
        votes[~first, j] += 1
    return votes + total / (3 * (np.abs(total) + 1))


def sure(pairs, n, heat):
    """ความมั่นใจของตัวจำแนก SVM (วิธีเดียวกับ SureSVM ใน hog_features.py)"""
    margins = np.tanh(pairs)
    out = np.zeros((len(pairs), n))
    for k, (i, j) in enumerate((i, j) for i in range(n) for j in range(i + 1, n)):
        out[:, i] += margins[:, k] / (n - 1)
        out[:, j] -= margins[:, k] / (n - 1)
    return softmax(out / heat)


class Part:
    """โมเดลหนึ่งส่วน (ตัวอ่านชื่อเอกสาร ตัวอ่านคำ หรือตัวจำแนก) เรียก predict_proba ได้เหมือนโมเดลของ scikit-learn"""
    def __init__(self, a):
        self.squeeze = [Shift(a[f"matrix{i}"], a[f"before{i}"], a[f"after{i}"]) for i in range(sum(k.startswith("matrix") for k in a))]
        self.a = {k: a[k] for k in ("beta", "heat", "keep", "width") if k in a}
        self.svm = Svm(*(a[k] for k in ("vectors", "coef", "counts", "bias", "gamma"))) if "vectors" in a else None
        self.forest = Forest(*(a[k] for k in ("feature", "threshold", "jump", "roots", "values"))) if "jump" in a else None

    def predict_proba(self, x):
        if self.svm:
            pairs = self.svm(self.squeeze[0](x))
            if "heat" in self.a:
                return sure(pairs, self.svm.n, float(self.a["heat"]))
            return softmax(one_against_rest(pairs, self.svm.n) * float(self.a["beta"]))
        if "width" in self.a:  # ตัวจำแนก: PCA -> [LDA, PCA บางส่วน] ต่อด้วยคะแนนจากตัวหนังสือ
            w = int(self.a["width"])
            page = self.squeeze[0](x[:, :w])
            return self.forest(np.hstack([self.squeeze[1](page), page[:, :int(self.a["keep"])], x[:, w:]]))
        return self.forest(np.hstack([s(x) for s in self.squeeze]))


def load(file):
    """คืน (ตัวจำแนก, ตัวอ่านชื่อเอกสาร, [ตัวอ่านคำ 2 ตัว], ค่าตั้งของ HOG, น้ำหนักของคะแนนตัวหนังสือ)"""
    with np.load(file, allow_pickle=False) as z:
        a = {k: z[k] for k in z.files}
    parts = [Part({k[len(p) + 1:]: v for k, v in a.items() if k.startswith(p + "/")}) for p in ("model", "reader", "words0", "words1")]
    return parts[0], parts[1], parts[2:], {"size": int(a["hog_size"]), "cell": int(a["hog_cell"])}, float(a["title_scale"])
