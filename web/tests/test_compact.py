"""โมเดลฉบับย่อต้องตอบเท่ากับโมเดลของ scikit-learn ที่ย่อมา ต้องติดตั้ง training/requirements.txt ก่อน"""
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("sklearn")
sys.path.insert(0, str(Path(__file__).parents[2] / "training"))
import compact  # noqa: E402
from hog_features import SureSVM, hog  # noqa: E402
from pack import part  # noqa: E402
from sklearn.calibration import CalibratedClassifierCV  # noqa: E402
from sklearn.decomposition import PCA  # noqa: E402
from sklearn.discriminant_analysis import LinearDiscriminantAnalysis  # noqa: E402
from sklearn.ensemble import RandomForestClassifier  # noqa: E402
from sklearn.pipeline import make_pipeline, make_union  # noqa: E402
from sklearn.svm import SVC  # noqa: E402

g = np.random.default_rng(0)
y = np.repeat(np.arange(5), 60)
x = (g.normal(size=(300, 12)) + y[:, None] * .4).astype(np.float32)
new = (g.normal(size=(80, 12)) + 1).astype(np.float32)


@pytest.mark.parametrize("model", [
    make_pipeline(make_union(LinearDiscriminantAnalysis(), PCA(6)), RandomForestClassifier(20, min_samples_leaf=3, random_state=0)),
    CalibratedClassifierCV(make_pipeline(PCA(8), SVC(C=2)), method="temperature", cv=3, ensemble=False),
])
def test_same_answers(model):
    model.fit(x, y)
    np.testing.assert_allclose(compact.Part(part(model)).predict_proba(new), model.predict_proba(new), atol=1e-5)


def test_same_answers_from_the_page_svm():
    model = SureSVM(make_pipeline(PCA(8), SVC(C=2, decision_function_shape="ovo")).fit(x, y))
    np.testing.assert_allclose(compact.Part(part(model)).predict_proba(new), model.predict_proba(new), atol=1e-5)


@pytest.mark.parametrize("size, cell, root", [((32, 160), 8, False), ((256, 256), 32, True), ((37, 45), 8, False)])
def test_same_hog_as_scikit_image(size, cell, root):
    old = pytest.importorskip("skimage.feature").hog
    images = g.integers(0, 256, (3, *size), np.uint8)
    images[1] = 0
    expected = [old(i, orientations=9, pixels_per_cell=(cell, cell), cells_per_block=(2, 2), block_norm="L2-Hys", transform_sqrt=root) for i in images]
    np.testing.assert_allclose(hog(images, cell, root), expected, atol=2e-6)
