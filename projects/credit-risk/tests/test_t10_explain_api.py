import numpy as np
from fastapi.testclient import TestClient
from src.credit_explain_api import create_explain_app
from src.credit_scoring_service import CreditScoringService
from src.credit_decision_engine import CreditPolicy

class FakeModel:
    def predict_proba(self, frame):
        return np.array([[.8, .2]])

class FakeExplanation:
    def __init__(self, scoring):
        self.scoring = scoring
    def explain(self, applicant, top_n=5):
        return {
            'calibrated_probability_default': .2,
            'uncalibrated_tree_probability': .3,
            'shap_base_value': .1,
            'shap_output_space': 'uncalibrated_tree_probability',
            'shap_contributions': [{'feature': 'loan_amnt', 'shap_value': .2, 'direction': 'aumenta_risco'}],
            'model_version': self.scoring.model_version,
            'explanation_note': 'Explicação de teste, não causal.',
        }

def test_api_explanation_contract():
    policy = CreditPolicy.from_file()
    app = create_explain_app(lambda: CreditScoringService(model=FakeModel()), policy,
                             explanation_factory=FakeExplanation)
    payload = {
        'person_age': 30, 'person_income': 55000.0,
        'person_home_ownership': 'RENT', 'person_emp_length': 5.0,
        'loan_intent': 'EDUCATION', 'loan_grade': 'B',
        'loan_amnt': 10000.0, 'loan_int_rate': 10.5,
        'cb_person_default_on_file': 'N', 'cb_person_cred_hist_length': 5,
    }
    with TestClient(app) as client:
        response = client.post('/credit/explain?top_n=3', json=payload)
        assert response.status_code == 200
        body = response.json()
        assert body['shap_output_space'] == 'uncalibrated_tree_probability'
        assert 'person_income' not in body
        assert client.get('/health').status_code == 200
        assert client.post('/credit/decision', json=payload).status_code == 200
        assert client.post('/credit/explain?top_n=0', json=payload).status_code == 422
