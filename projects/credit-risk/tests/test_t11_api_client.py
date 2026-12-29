import json
import httpx
import pytest
from dashboard.api_client import CreditAPIClient, DashboardAPIError, validate_base_url

PAYLOAD = {'person_age': 30, 'person_income': 55000.0}

def transport(handler):
    return httpx.MockTransport(handler)

def test_api_client_success():
    def handler(request):
        if request.url.path == '/credit/score':
            return httpx.Response(200, json={'probability_default': .2})
        if request.url.path == '/credit/decision':
            return httpx.Response(200, json={'probability_default': .2, 'recommendation': 'revisao_manual'})
        if request.url.path == '/credit/explain':
            return httpx.Response(200, json={'calibrated_probability_default': .2, 'shap_contributions': []})
        return httpx.Response(404)
    result = CreditAPIClient(transport=transport(handler)).analyze(PAYLOAD)
    assert result['score']['probability_default'] == .2
    assert result['explanation'] is not None


def test_shap_failure_does_not_block_decision():
    def handler(request):
        if request.url.path == '/credit/explain':
            return httpx.Response(503, json={'detail':'unavailable'})
        return httpx.Response(200, json={'probability_default': .2})
    result = CreditAPIClient(transport=transport(handler)).analyze(PAYLOAD)
    assert result['explanation'] is None
    assert result['explanation_error']


def test_inconsistent_scores_rejected():
    def handler(request):
        return httpx.Response(200, json={'probability_default': .2 if request.url.path.endswith('score') else .3})
    with pytest.raises(DashboardAPIError, match='inconsistentes'):
        CreditAPIClient(transport=transport(handler)).analyze(PAYLOAD)

@pytest.mark.parametrize('url', ['https://example.com', 'http://192.168.1.10:8000', 'http://localhost:8000/path'])
def test_remote_urls_rejected(url):
    with pytest.raises(ValueError):
        validate_base_url(url)
