"""Integração FastAPI: scoring -> decisão -> SHAP com o artefato real T05.

Usa dados de demonstração, não realiza decisões de crédito reais.
"""
from pathlib import Path
import math
import pytest
from fastapi.testclient import TestClient
from src.credit_explain_api import create_explain_app
from src.credit_scoring_service import CreditScoringService

ARTIFACT = Path('artifacts/t05/t05_calibrated_pipeline.joblib')

@pytest.fixture
def applicant():
    return {
        'person_age': 30, 'person_income': 55000.0,
        'person_home_ownership': 'RENT', 'person_emp_length': 5.0,
        'loan_intent': 'EDUCATION', 'loan_grade': 'B',
        'loan_amnt': 10000.0, 'loan_int_rate': 10.5,
        'cb_person_default_on_file': 'N', 'cb_person_cred_hist_length': 5,
    }

@pytest.fixture
def real_client():
    if not ARTIFACT.is_file():
        pytest.skip('Modelo T05 não encontrado; execute a T05 para gerar o artefato local.')
    # Só carregar o joblib gerado localmente e considerado confiável.
    app = create_explain_app(service_factory=CreditScoringService)
    with TestClient(app) as client:
        yield client


def test_e2e_real_model_contract(real_client, applicant):
    assert real_client.get('/health').json()['status'] == 'ok'
    info = real_client.get('/model/info')
    assert info.status_code == 200

    score = real_client.post('/credit/score', json=applicant)
    decision = real_client.post('/credit/decision', json=applicant)
    explain = real_client.post('/credit/explain?top_n=5', json=applicant)
    assert score.status_code == 200, score.text[:250]
    assert decision.status_code == 200, decision.text[:250]
    assert explain.status_code == 200, explain.text[:250]

    s, d, e = score.json(), decision.json(), explain.json()
    pd = s['probability_default']
    assert 0 <= pd <= 1 and math.isfinite(pd)
    assert abs(pd - d['probability_default']) < 1e-8
    assert abs(pd - e['calibrated_probability_default']) < 1e-8
    assert s['model_version'] == d['model_version'] == e['model_version']
    assert d['human_review_required'] is True
    assert d['recommendation'] in {'aprovacao_recomendada', 'revisao_manual', 'recusa_recomendada'}
    assert len(e['shap_contributions']) <= 5
    assert e['shap_output_space'] == 'uncalibrated_tree_probability'
    assert 0 <= e['uncalibrated_tree_probability'] <= 1
    assert 'input_features' not in s
    assert 'person_income' not in s and 'person_income' not in d


def test_e2e_invalid_request_rejected(real_client, applicant):
    applicant['person_income'] = -100.0
    for endpoint in ('/credit/score', '/credit/decision', '/credit/explain'):
        response = real_client.post(endpoint, json=applicant)
        assert response.status_code == 422


def test_e2e_openapi_exposes_all_routes(real_client):
    response = real_client.get('/openapi.json')
    assert response.status_code == 200
    paths = response.json()['paths']
    assert {'/credit/score', '/credit/decision', '/credit/explain', '/health', '/model/info'} <= set(paths)
