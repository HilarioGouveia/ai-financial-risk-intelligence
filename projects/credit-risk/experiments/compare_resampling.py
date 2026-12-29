"""T03-B: comparação exploratória, sem tocar no teste final nem nos artefatos."""
from pathlib import Path
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE, SMOTENC, RandomOverSampler
from sklearn.metrics import precision_score, recall_score, f1_score, average_precision_score
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from src.config import CATEGORICAL_COLS, NUMERIC_COLS, RANDOM_STATE, TARGET_COL
from src.fase1_eda import run_eda
from src.fase2_preprocessing import run_structural_cleaning
from src.fase4_data_split import CreditRiskPreprocessor


def compare():
    raw = run_eda()["df"]
    clean = run_structural_cleaning(raw, persist=False)["df_silver"]
    X, y = clean[NUMERIC_COLS + CATEGORICAL_COLS], clean[TARGET_COL].astype(int)
    # Primeiro reservar teste final; NÃO usar para comparar estratégias.
    X_dev, _, y_dev, _ = train_test_split(X, y, test_size=.2, stratify=y, random_state=RANDOM_STATE)
    X_train, X_val, y_train, y_val = train_test_split(
        X_dev, y_dev, test_size=.25, stratify=y_dev, random_state=RANDOM_STATE
    )
    pre = CreditRiskPreprocessor().fit(X_train)
    train = pre.transform(X_train)
    val = pre.transform(X_val)
    results = []

    def score(name, train_features, labels, class_weight=None):
        clf = DecisionTreeClassifier(max_depth=7, class_weight=class_weight, random_state=RANDOM_STATE)
        clf.fit(train_features, labels)
        pred = clf.predict(val)
        prob = clf.predict_proba(val)[:, 1]
        results.append({
            "estrategia": name, "precision": precision_score(y_val, pred, zero_division=0),
            "recall": recall_score(y_val, pred, zero_division=0),
            "f1": f1_score(y_val, pred, zero_division=0),
            "pr_auc": average_precision_score(y_val, prob),
            "n_treino": len(labels),
        })

    score("Sem reamostragem + class_weight", train, y_train, class_weight="balanced")
    ros_X, ros_y = RandomOverSampler(random_state=RANDOM_STATE).fit_resample(train, y_train)
    score("RandomOverSampler", ros_X, ros_y)
    legacy_X, legacy_y = SMOTE(random_state=RANDOM_STATE).fit_resample(train, y_train)
    score("SMOTE apos OneHot (legado)", legacy_X, legacy_y)

    # SMOTENC recebe categorias nominais, ANTES do One-Hot Encoding.
    # Atributos numéricos já imputados/clipados com parâmetros do treino.
    numeric = train[pre.continuous_feature_names_].reset_index(drop=True)
    cats = X_train[CATEGORICAL_COLS].reset_index(drop=True).astype(str)
    mixed = pd.concat([numeric, cats], axis=1)
    nc = SMOTENC(categorical_features=CATEGORICAL_COLS, random_state=RANDOM_STATE)
    nc_X, nc_y = nc.fit_resample(mixed, y_train.reset_index(drop=True))
    nc_X = pd.DataFrame(nc_X, columns=mixed.columns)
    nc_num = nc_X[pre.continuous_feature_names_].astype(float).reset_index(drop=True)
    nc_encoded = pd.DataFrame(
        pre.ohe_.transform(nc_X[CATEGORICAL_COLS].astype(str)),
        columns=pre.cat_feature_names_,
    )
    nc_features = pd.concat([nc_num, nc_encoded], axis=1)[pre.all_feature_names_]
    score("SMOTENC antes do OneHot", nc_features, nc_y)

    out = pd.DataFrame(results).sort_values("pr_auc", ascending=False)
    target = Path("artifacts/reports/t03b_resampling_validation.csv")
    target.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(target, index=False)
    print(out.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    print(f"\nRelatorio salvo: {target}")
    print("ATENCAO: comparacao na validacao; nao escolhe modelo pelo teste final.")


if __name__ == "__main__":
    compare()
