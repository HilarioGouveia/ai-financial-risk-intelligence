import numpy as np
from sklearn.metrics import brier_score_loss
from experiments.t05_calibration import scores, make_calibrator
from experiments.t04_cross_validation import build_search


def test_scores_and_calibration_configuration():
    y = np.array([0, 0, 1, 1])
    p = np.array([.1, .2, .7, .9])
    assert abs(scores(y, p)['brier'] - brier_score_loss(y, p)) < 1e-12
    base = build_search().estimator
    cal = make_calibrator(base, 'sigmoid', folds=3)
    assert cal.method == 'sigmoid'
    assert cal.cv.n_splits == 3
    assert cal.ensemble is False
