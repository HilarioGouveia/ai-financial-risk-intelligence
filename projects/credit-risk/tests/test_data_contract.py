import pandas as pd
import pytest
from src.config import NUMERIC_COLS, CATEGORICAL_COLS, TARGET_COL
from src.fase2_preprocessing import run_structural_cleaning


def test_schema_and_target(credit_df):
    required = set(NUMERIC_COLS + CATEGORICAL_COLS + [TARGET_COL])
    assert required.issubset(credit_df.columns)
    assert set(credit_df[TARGET_COL].unique()) == {0, 1}
    assert credit_df['person_income'].gt(0).all()


def test_structural_cleaning_does_not_mutate_input(credit_df):
    original = credit_df.copy(deep=True)
    dirty = pd.concat([credit_df, credit_df.iloc[[0]]], ignore_index=True)
    dirty.loc[len(dirty)] = dirty.iloc[0]
    dirty.loc[len(dirty)-1, 'person_age'] = 123
    result = run_structural_cleaning(dirty, persist=False)
    silver = result['df_silver']
    assert silver['person_age'].le(80).all()
    assert not silver.duplicated().any()
    pd.testing.assert_frame_equal(credit_df, original)


def test_missing_required_column_is_rejected(credit_df):
    from src.fase4_data_split import CreditRiskPreprocessor
    with pytest.raises(KeyError):
        CreditRiskPreprocessor().fit(credit_df.drop(columns=['person_income']))
