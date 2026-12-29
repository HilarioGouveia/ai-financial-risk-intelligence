import numpy as np
import pandas as pd
from src.config import NUMERIC_COLS, CATEGORICAL_COLS
from src.fase3_feature_engineering import engineer_domain_features
from src.fase4_data_split import CreditRiskPreprocessor

COLS = NUMERIC_COLS + CATEGORICAL_COLS


def test_feature_engineering_formulas(credit_df):
    row = credit_df.iloc[[0]].copy()
    result = engineer_domain_features(row)
    expected = float(row['loan_amnt'].iloc[0] / row['person_income'].iloc[0] * 100)
    assert np.isclose(result['comprometimento_renda'].iloc[0], expected)
    assert np.isfinite(result['valor_por_ano_credito'].iloc[0])


def test_preprocessor_is_deterministic(credit_df):
    pre = CreditRiskPreprocessor().fit(credit_df[COLS])
    a = pre.transform(credit_df[COLS])
    b = pre.transform(credit_df[COLS])
    pd.testing.assert_frame_equal(a, b)
    assert list(a.columns) == pre.all_feature_names_
    assert np.isfinite(a.to_numpy()).all()


def test_unknown_category_does_not_break_inference(credit_df):
    pre = CreditRiskPreprocessor().fit(credit_df.iloc[:100][COLS])
    unusual = credit_df.iloc[[101]][COLS].copy()
    unusual['loan_intent'] = 'UNKNOWN_INTENT'
    output = pre.transform(unusual)
    assert len(output) == 1
    assert np.isfinite(output.to_numpy()).all()


def test_test_distribution_cannot_refit_statistics(credit_df):
    pre = CreditRiskPreprocessor().fit(credit_df.iloc[:100][COLS])
    old_stats = pre.num_imputer_.statistics_.copy()
    old_bounds = (pre.income_lower_, pre.income_upper_)
    shifted = credit_df.iloc[100:][COLS].copy()
    shifted['person_income'] = 1e9
    pre.transform(shifted)
    assert np.array_equal(pre.num_imputer_.statistics_, old_stats)
    assert old_bounds == (pre.income_lower_, pre.income_upper_)
