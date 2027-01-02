import numpy as np
import pytest
from src.credit_scoring_service import (
    CreditScoringService, InputValidationError, ModelUnavailableError, validate_applicant,
)

@pytest.fixture
def applicant():
    return {
        'person_age': 30, 'person_income': 55000, 'person_home_ownership': 'RENT',
        'person_emp_length': 5, 'loan_intent': 'EDUCATION', 'loan_grade': 'B',
        'loan_amnt': 10000, 'loan_int_rate': 10.5,
        'cb_person_default_on_file': 'N', 'cb_person_cred_hist_length': 5,
    }

class FakeModel:
    def predict_proba(self, X):
        assert 'loan_percent_income' in X.columns
        return np.tile(np.array([[.23, .77]]), (len(X), 1))


def test_derived_feature_and_no_mutation(applicant):
    original = applicant.copy()
    clean = validate_applicant(applicant)
    assert clean['loan_percent_income'] == pytest.approx(10000/55000)
    assert applicant == original


def test_scoring_contract(applicant):
    res = CreditScoringService(model=FakeModel()).score(applicant)
    assert res.probability_default == pytest.approx(.77)
    assert res.probability_default_pct == 77
    assert res.label_at_threshold == 'alto_risco'
    assert res.to_dict()['model_version']


def test_batch_scoring_uses_ordered_t05_features(applicant):
    from src.config import NUMERIC_COLS, CATEGORICAL_COLS
    clean = validate_applicant(applicant)
    frame = __import__('pandas').DataFrame([clean])[list(NUMERIC_COLS) + list(CATEGORICAL_COLS)]
    values = CreditScoringService(model=FakeModel()).predict_probabilities(frame)
    assert values.tolist() == pytest.approx([.77])

@pytest.mark.parametrize('field,value', [
    ('person_income', 0), ('person_age', 15), ('person_emp_length', 30),
    ('loan_int_rate', float('nan')), ('loan_grade', 'Z'),
    ('loan_amnt', -100), ('cb_person_cred_hist_length', 99),
])
def test_invalid_input_rejected(applicant, field, value):
    applicant[field] = value
    with pytest.raises(InputValidationError):
        validate_applicant(applicant)


def test_missing_model_is_explicit(applicant, tmp_path):
    service = CreditScoringService(model_path=tmp_path / 'missing.joblib')
    with pytest.raises(ModelUnavailableError):
        service.score(applicant)


def test_threshold_is_configurable(applicant):
    service = CreditScoringService(model=FakeModel(), threshold=.8)
    assert service.score(applicant).label_at_threshold == 'baixo_risco'
