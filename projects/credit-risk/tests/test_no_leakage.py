import numpy as np
import pandas as pd
from src.config import NUMERIC_COLS, CATEGORICAL_COLS
from src.fase4_data_split import CreditRiskPreprocessor, prepare_modeling_datasets


def make_data(n=120):
    rng = np.random.default_rng(42)
    df = pd.DataFrame({
        "person_age": rng.integers(20, 65, n),
        "person_income": rng.integers(25000, 120000, n).astype(float),
        "person_emp_length": rng.integers(0, 20, n).astype(float),
        "loan_amnt": rng.integers(1000, 20000, n).astype(float),
        "loan_int_rate": rng.uniform(5, 25, n),
        "loan_percent_income": rng.uniform(.02, .4, n),
        "cb_person_cred_hist_length": rng.integers(1, 20, n),
        "person_home_ownership": rng.choice(['RENT','OWN'], n),
        "loan_intent": rng.choice(['PERSONAL','EDUCATION'], n),
        "loan_grade": rng.choice(['A','B'], n),
        "cb_person_default_on_file": rng.choice(['N','Y'], n),
        "loan_status": np.array([0]*90+[1]*30),
    })
    return df


def test_transform_does_not_refit_on_test():
    df = make_data()
    pre = CreditRiskPreprocessor().fit(df.iloc[:80][NUMERIC_COLS + CATEGORICAL_COLS])
    medians = pre.num_imputer_.statistics_.copy()
    low, high = pre.income_lower_, pre.income_upper_
    unusual = df.iloc[80:][NUMERIC_COLS + CATEGORICAL_COLS].copy()
    unusual.loc[:, 'person_income'] = 1e9
    pre.transform(unusual)
    assert np.array_equal(pre.num_imputer_.statistics_, medians)
    assert (pre.income_lower_, pre.income_upper_) == (low, high)


def test_split_and_scaler_train_only():
    result = prepare_modeling_datasets(make_data())
    assert len(result['y_test']) == 24
    assert len(result['y_train_before_smote']) == 96
    assert len(result['y_train_bal']) > len(result['y_train_before_smote'])
    assert set(result['y_test'].unique()) == {0, 1}
    assert np.isfinite(result['X_test_knn'].to_numpy()).all()
    # Scaler ajustado no treino original, não no treino sintético.
    assert result['scaler'].n_samples_seen_ == len(result['y_train_before_smote'])
