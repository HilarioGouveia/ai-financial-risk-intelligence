import pytest
from fastapi.testclient import TestClient
from src.credit_api import create_app
from src.credit_scoring_service import CreditScoringService
import numpy as np

class FakeModel:
    def predict_proba(self, frame):
        return np.array([[.23, .77]])

@pytest.fixture
def client():
    app = create_app(lambda: CreditScoringService(model=FakeModel()))
    with TestClient(app) as c:
        yield c

@pytest.fixture
def payload():
    return {
        'person_age': 30, 'person_income': 55000.0,
        'person_home_ownership': 'RENT', 'person_emp_length': 5.0,
        'loan_intent': 'EDUCATION', 'loan_grade': 'B',
        'loan_amnt': 10000.0, 'loan_int_rate': 10.5,
        'cb_person_default_on_file': 'N', 'cb_person_cred_hist_length': 5,
    }

def test_health_and_info(client):
    assert client.get('/health').json()['status'] == 'ok'
    info = client.get('/model/info')
    assert info.status_code == 200
    assert info.json()['status'] == 'candidate'

def test_score_success_and_no_pii_echo(client, payload):
    response = client.post('/credit/score', json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body['probability_default'] == pytest.approx(.77)
    assert body['label_at_threshold'] == 'alto_risco'
    assert 'input_features' not in body
    assert 'person_income' not in body

def test_invalid_input_returns_422(client, payload):
    payload['person_income'] = -1.0
    assert client.post('/credit/score', json=payload).status_code == 422

def test_missing_field_returns_422(client, payload):
    payload.pop('loan_grade')
    assert client.post('/credit/score', json=payload).status_code == 422

def test_unknown_field_returns_422(client, payload):
    payload['secret'] = 'unexpected'
    assert client.post('/credit/score', json=payload).status_code == 422

def test_openapi_has_score_endpoint(client):
    assert '/credit/score' in client.get('/openapi.json').json()['paths']
