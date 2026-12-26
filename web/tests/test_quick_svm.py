"""SVM แบบคูณเมทริกซ์ต้องได้ค่าเท่ากับ scikit-learn"""
import sys
from pathlib import Path

import numpy as np
from sklearn.svm import SVC

sys.path.insert(0, str(Path(__file__).parents[2] / "training"))
from hog_features import quick  # noqa: E402


def test_quick_svm_matches_scikit_learn():
    rng = np.random.default_rng(0)
    y = np.repeat(np.arange(5), 40)
    x = rng.normal(size=(200, 6)) + y[:, None] * 0.4
    new = rng.normal(size=(30, 6)) + 1
    model = SVC(C=2, decision_function_shape="ovo").fit(x, y)
    expected, labels = model.decision_function(new), model.predict(new)
    quick(model)
    np.testing.assert_allclose(model.decision_function(new), expected, atol=1e-10)
    assert (model.predict(new) == labels).all()
