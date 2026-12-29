from experiments.t04_cross_validation import build_search
from imblearn.pipeline import Pipeline
from sklearn.model_selection import StratifiedKFold


def test_cv_pipeline_contains_preprocessing_and_sampler():
    search = build_search(cv_splits=3)
    assert isinstance(search.estimator, Pipeline)
    assert list(search.estimator.named_steps) == ["prep", "sampler", "model"]
    assert isinstance(search.cv, StratifiedKFold)
    assert search.refit is True
    assert search.scoring == "average_precision"
    assert len(search.param_grid) == 2
