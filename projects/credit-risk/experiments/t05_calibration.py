"""T05: comparar sigmoid/isotonic em validacao, refitar no desenvolvimento, avaliar teste."""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV, calibration_curve
from sklearn.metrics import brier_score_loss, log_loss, average_precision_score, roc_auc_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from src.config import NUMERIC_COLS, CATEGORICAL_COLS, TARGET_COL, TEST_SIZE, RANDOM_STATE
from src.fase1_eda import run_eda
from src.fase2_preprocessing import run_structural_cleaning
from experiments.t04_cross_validation import build_search

OUT = Path('artifacts/t05')


def scores(y, p):
    p = np.asarray(p, dtype=float)
    return {
        'brier': float(brier_score_loss(y, p)),
        'log_loss': float(log_loss(y, p, labels=[0, 1])),
        'pr_auc': float(average_precision_score(y, p)),
        'roc_auc': float(roc_auc_score(y, p)),
    }


def make_calibrator(estimator, method, folds=3):
    cv = StratifiedKFold(n_splits=folds, shuffle=True, random_state=RANDOM_STATE)
    return CalibratedClassifierCV(estimator=clone(estimator), method=method, cv=cv, ensemble=False)


def run(output_dir=OUT):
    # Congela hiperparametros T04, sem nova busca no teste.
    raw = run_eda()['df']
    clean = run_structural_cleaning(raw, persist=False)['df_silver']
    cols = list(NUMERIC_COLS) + list(CATEGORICAL_COLS)
    X, y = clean[cols].copy(), clean[TARGET_COL].astype(int).copy()
    X_dev, X_test, y_dev, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, stratify=y, random_state=RANDOM_STATE
    )
    X_fit, X_val, y_fit, y_val = train_test_split(
        X_dev, y_dev, test_size=.25, stratify=y_dev, random_state=RANDOM_STATE
    )
    base = build_search().estimator
    base.set_params(
        sampler='passthrough', model__class_weight='balanced',
        model__max_depth=9, model__min_samples_leaf=10,
    )
    candidates = {'uncalibrated': clone(base)}
    for method in ('sigmoid', 'isotonic'):
        candidates[method] = make_calibrator(base, method, folds=3)
    rows = []
    for name, model in candidates.items():
        model.fit(X_fit, y_fit)
        p = model.predict_proba(X_val)[:, 1]
        rows.append({'method': name, **scores(y_val, p)})
    selection = pd.DataFrame(rows).sort_values(['brier', 'log_loss', 'method'])
    chosen = selection.iloc[0]['method']
    # Refit no desenvolvimento completo. A calibracao CV nunca usa X_test.
    final_model = clone(base) if chosen == 'uncalibrated' else make_calibrator(base, chosen, folds=5)
    final_model.fit(X_dev, y_dev)
    p_test = final_model.predict_proba(X_test)[:, 1]
    result = {
        'chosen_method': chosen,
        'selection_metric': 'validation_brier',
        'validation_candidates': rows,
        'test_metrics': scores(y_test, p_test),
        'n_dev': len(y_dev), 'n_test': len(y_test),
        'note': 'Teste ja utilizado na T04; nao e validacao externa inedita.',
    }
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    selection.to_csv(output_dir / 'validation_calibration_comparison.csv', index=False)
    prob_true, prob_pred = calibration_curve(y_test, p_test, n_bins=10, strategy='quantile')
    pd.DataFrame({'predicted_mean': prob_pred, 'observed_fraction': prob_true}).to_csv(
        output_dir / 'reliability_bins.csv', index=False
    )
    (output_dir / 'calibration_metrics.json').write_text(
        json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8'
    )
    joblib.dump(final_model, output_dir / 't05_calibrated_pipeline.joblib')
    print(selection.to_string(index=False, float_format=lambda x: f'{x:.5f}'))
    print('Metodo selecionado:', chosen)
    print('Teste:', result['test_metrics'])
    print('Artefatos:', output_dir.resolve())
    return result


if __name__ == '__main__':
    run()
