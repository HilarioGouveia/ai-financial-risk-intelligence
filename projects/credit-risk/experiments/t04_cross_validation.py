"""T04: CV estratificada com transformacoes por fold e teste final isolado."""
from pathlib import Path
import json
import joblib
import numpy as np
import pandas as pd
from imblearn.pipeline import Pipeline
from imblearn.over_sampling import RandomOverSampler
from sklearn.metrics import (
    average_precision_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix,
)
from sklearn.model_selection import StratifiedKFold, GridSearchCV, train_test_split
from sklearn.tree import DecisionTreeClassifier
from src.config import CATEGORICAL_COLS, NUMERIC_COLS, RANDOM_STATE, TARGET_COL, TEST_SIZE
from src.fase1_eda import run_eda
from src.fase2_preprocessing import run_structural_cleaning
from src.fase4_data_split import CreditRiskPreprocessor

OUT = Path("artifacts/t04")


def build_search(cv_splits=5):
    """Todos os fits, inclusive o ROS, ocorrem dentro de cada fold."""
    pipe = Pipeline([
        ("prep", CreditRiskPreprocessor()),
        ("sampler", "passthrough"),
        ("model", DecisionTreeClassifier(random_state=RANDOM_STATE)),
    ])
    grids = [
        {
            "sampler": ["passthrough"],
            "model__class_weight": ["balanced"],
            "model__max_depth": [3, 5, 7, 9],
            "model__min_samples_leaf": [1, 10, 30],
        },
        {
            "sampler": [RandomOverSampler(random_state=RANDOM_STATE)],
            "model__class_weight": [None],
            "model__max_depth": [3, 5, 7, 9],
            "model__min_samples_leaf": [1, 10, 30],
        },
    ]
    cv = StratifiedKFold(n_splits=cv_splits, shuffle=True, random_state=RANDOM_STATE)
    return GridSearchCV(
        pipe, grids, scoring="average_precision", cv=cv,
        refit=True, n_jobs=-1, return_train_score=False, error_score="raise",
    )


def run(df=None, output_dir=OUT, cv_splits=5):
    if df is None:
        raw = run_eda()["df"]
        df = run_structural_cleaning(raw, persist=False)["df_silver"]
    cols = list(NUMERIC_COLS) + list(CATEGORICAL_COLS)
    X, y = df[cols].copy(), df[TARGET_COL].astype(int).copy()
    # O conjunto de teste não participa de busca, calibracao nem selecao.
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=TEST_SIZE, stratify=y, random_state=RANDOM_STATE
    )
    search = build_search(cv_splits=cv_splits)
    search.fit(X_train, y_train)
    results = pd.DataFrame(search.cv_results_)
    report = results[[
        "params", "mean_test_score", "std_test_score", "rank_test_score"
    ]].sort_values("rank_test_score").copy()
    report["params"] = report["params"].map(str)
    # Uma unica avaliacao do teste apos fixar a configuracao via CV.
    best = search.best_estimator_
    probabilities = best.predict_proba(X_test)[:, 1]
    predictions = best.predict(X_test)
    cm = confusion_matrix(y_test, predictions, labels=[0, 1])
    metrics = {
        "cv_best_pr_auc_mean": float(search.best_score_),
        "cv_best_params": str(search.best_params_),
        "test_pr_auc": float(average_precision_score(y_test, probabilities)),
        "test_roc_auc": float(roc_auc_score(y_test, probabilities)),
        "test_precision": float(precision_score(y_test, predictions, zero_division=0)),
        "test_recall": float(recall_score(y_test, predictions, zero_division=0)),
        "test_f1": float(f1_score(y_test, predictions, zero_division=0)),
        "test_tn": int(cm[0, 0]), "test_fp": int(cm[0, 1]),
        "test_fn": int(cm[1, 0]), "test_tp": int(cm[1, 1]),
        "n_train": len(X_train), "n_test": len(X_test),
        "selection_metric": "average_precision (PR-AUC)",
        "threshold": 0.5,
    }
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    report.to_csv(output_dir / "cv_results.csv", index=False)
    (output_dir / "final_test_metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    # Nunca substituir o inference_bundle.joblib da fase 7.
    joblib.dump(best, output_dir / "t04_best_pipeline.joblib")
    print("Melhor configuracao (CV):", search.best_params_)
    print("PR-AUC media da CV:", round(search.best_score_, 4))
    print("Teste final (avaliado uma vez):")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print("Artefatos:", output_dir.resolve())
    return metrics


if __name__ == "__main__":
    run()
