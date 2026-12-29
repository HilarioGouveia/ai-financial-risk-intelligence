import numpy as np
import joblib
from sklearn.metrics import brier_score_loss
from src.config import NUMERIC_COLS, CATEGORICAL_COLS, TARGET_COL
from experiments.t04_cross_validation import build_search
from experiments.t05_calibration import make_calibrator, scores

COLS = NUMERIC_COLS + CATEGORICAL_COLS


def candidate():
    model = build_search(cv_splits=3).estimator
    return model.set_params(sampler='passthrough', model__class_weight='balanced',
                            model__max_depth=9, model__min_samples_leaf=10)


def test_pipeline_predicts_probabilities_and_roundtrip(credit_df, tmp_path):
    X, y = credit_df[COLS], credit_df[TARGET_COL]
    model = candidate().fit(X, y)
    p = model.predict_proba(X.iloc[:8])[:, 1]
    assert p.shape == (8,)
    assert np.isfinite(p).all() and ((p >= 0) & (p <= 1)).all()
    path = tmp_path / 'model.joblib'
    joblib.dump(model, path)
    loaded = joblib.load(path)  # Somente artefato criado pelo próprio teste.
    np.testing.assert_allclose(p, loaded.predict_proba(X.iloc[:8])[:, 1], rtol=0, atol=1e-12)


def test_calibrated_pipeline_smoke(credit_df):
    X, y = credit_df[COLS], credit_df[TARGET_COL]
    model = make_calibrator(candidate(), 'sigmoid', folds=3)
    model.fit(X, y)
    p = model.predict_proba(X.iloc[:10])[:, 1]
    assert np.isfinite(p).all()
    assert np.all((p >= 0) & (p <= 1))
    assert np.isfinite(scores(y.iloc[:10], p)['brier']) if len(set(y.iloc[:10])) > 1 else np.isfinite(brier_score_loss(y.iloc[:10], p))
