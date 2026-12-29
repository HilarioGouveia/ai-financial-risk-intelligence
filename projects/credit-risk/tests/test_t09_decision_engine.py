import numpy as np
import pytest
from fastapi.testclient import TestClient
from src.credit_decision_engine import CreditDecisionEngine, CreditPolicy, PolicyError
from src.credit_decision_api import create_decision_app
from src.credit_scoring_service import CreditScoringService

@pytest.fixture
def policy():
    return CreditPolicy.from_dict({
        'policy_id': 'test-policy', 'policy_version': '1.0',
        'approval_max_pd': .10, 'review_max_pd': .35,
        'max_loan_to_annual_income': .40,
        'manual_review_if_previous_default': True,
    })

@pytest.fixture
def applicant():
    return {
        'person_age': 30, 'person_income': 55000.0,
        'person_home_ownership': 'RENT', 'person_emp_length': 5.0,
        'loan_intent': 'EDUCATION', 'loan_grade': 'B',
        'loan_amnt': 10000.0, 'loan_int_rate': 10.5,
        'cb_person_default_on_file': 'N', 'cb_person_cred_hist_length': 5,
    }

@pytest.mark.parametrize('pd,expected', [
    (.05, 'aprovacao_recomendada'), (.20, 'revisao_manual'),
    (.50, 'recusa_recomendada'),
])
def test_pd_bands(policy, applicant, pd, expected):
    result = CreditDecisionEngine(policy).evaluate(pd, applicant)
    assert result.recommendation == expected
    assert result.human_review_required is True
    assert result.policy_version == '1.0'


def test_extra_risk_triggers_review(policy, applicant):
    applicant['loan_amnt'] = 30000.0
    result = CreditDecisionEngine(policy).evaluate(.05, applicant)
    assert result.recommendation == 'revisao_manual'
    assert 'VALOR_RENDA_ACIMA_LIMITE' in result.reason_codes


def test_previous_default_triggers_review(policy, applicant):
    applicant['cb_person_default_on_file'] = 'Y'
    assert CreditDecisionEngine(policy).evaluate(.05, applicant).recommendation == 'revisao_manual'


def test_invalid_policy():
    with pytest.raises(PolicyError):
        CreditPolicy.from_dict({'policy_id': 'x', 'policy_version': '1',
            'approval_max_pd': .5, 'review_max_pd': .2,
            'max_loan_to_annual_income': .4,
            'manual_review_if_previous_default': True})

class FakeModel:
    def predict_proba(self, frame):
        return np.array([[.8, .2]])


def test_decision_endpoint(policy, applicant):
    app = create_decision_app(lambda: CreditScoringService(model=FakeModel()), policy)
    with TestClient(app) as client:
        response = client.post('/credit/decision', json=applicant)
        assert response.status_code == 200
        body = response.json()
        assert body['recommendation'] == 'revisao_manual'
        assert body['human_review_required'] is True
        assert body['model_version']
        assert 'person_income' not in body
