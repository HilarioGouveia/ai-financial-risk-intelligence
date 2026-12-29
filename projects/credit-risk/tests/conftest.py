import numpy as np
import pandas as pd
import pytest

@pytest.fixture
def credit_df():
    """Amostra sintética apenas para testes, não para métricas de negócio."""
    n = 160
    rng = np.random.default_rng(2026)
    age = rng.integers(21, 66, n)
    income = rng.integers(22000, 145000, n).astype(float)
    loan = rng.integers(1500, 25000, n).astype(float)
    df = pd.DataFrame({
        'person_age': age,
        'person_income': income,
        'person_home_ownership': rng.choice(['RENT','OWN','MORTGAGE'], n),
        'person_emp_length': rng.integers(0, 15, n).astype(float),
        'loan_intent': rng.choice(['EDUCATION','PERSONAL','MEDICAL'], n),
        'loan_grade': rng.choice(['A','B','C'], n),
        'loan_amnt': loan,
        'loan_int_rate': rng.uniform(5, 25, n),
        'loan_status': np.array([0]*120 + [1]*40),
        'loan_percent_income': loan/income,
        'cb_person_default_on_file': rng.choice(['Y','N'], n),
        'cb_person_cred_hist_length': rng.integers(1, 18, n),
    })
    df.loc[[1, 9], 'loan_int_rate'] = np.nan
    df.loc[[2, 12], 'person_emp_length'] = np.nan
    return df
