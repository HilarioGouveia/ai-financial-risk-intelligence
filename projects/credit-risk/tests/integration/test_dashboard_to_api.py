"""Fluxo HTTP do cliente do dashboard até a API real com modelo simulado."""
import httpx
import numpy as np
from fastapi.testclient import TestClient
from dashboard.api_client import CreditAPIClient
from src.credit_explain_api import create_explain_app
from src.credit_decision_engine import CreditPolicy
from src.credit_scoring_service import CreditScoringService

class FakeModel:
    def predict_proba(self, X):
        return np.array([[0.8, 0.2]])

class FakeExplanation:
    def __init__(self, scoring):
        self.scoring = scoring
    def explain(self, applicant, top_n=5):
        return {
            'calibrated_probability_default': .2,
            'uncalibrated_tree_probability': .3,
            'shap_base_value': .1,
            'shap_output_space': 'uncalibrated_tree_probability',
            'shap_contributions': [
                {'feature': 'loan_amnt', 'shap_value': .2, 'direction': 'aumenta_risco'}
            ],
            'model_version': self.scoring.model_version,
            'explanation_note': 'Explicação simulada somente para teste de integração.',
        }


def test_dashboard_http_flow():
    policy = CreditPolicy.from_file()
    app = create_explain_app(
        service_factory=lambda: CreditScoringService(model=FakeModel()),
        policy=policy, explanation_factory=FakeExplanation,
    )
    payload = {
        'person_age': 30, 'person_income': 55000.0,
        'person_home_ownership': 'RENT', 'person_emp_length': 5.0,
        'loan_intent': 'EDUCATION', 'loan_grade': 'B',
        'loan_amnt': 10000.0, 'loan_int_rate': 10.5,
        'cb_person_default_on_file': 'N', 'cb_person_cred_hist_length': 5,
    }
    with TestClient(app) as test_client:
        def handler(request: httpx.Request):
            # Repassa a requisição HTTP simulada para a aplicação FastAPI real.
            response = test_client.request(
                request.method,
                str(request.url.path) + (('?' + request.url.query.decode()) if request.url.query else ''),
                content=request.content,
                headers={'content-type': 'application/json'},
            )
            return httpx.Response(response.status_code, content=response.content,
                                  headers={'content-type': response.headers.get('content-type', 'application/json')})
        client = CreditAPIClient(transport=httpx.MockTransport(handler))
        assert client.health()['status'] == 'ok'
        result = client.analyze(payload)
        assert result['score']['probability_default'] == .2
        assert result['decision']['recommendation'] == 'revisao_manual'
        assert result['explanation']['shap_contributions'][0]['feature'] == 'loan_amnt'
