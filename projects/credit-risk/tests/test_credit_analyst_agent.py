import pytest
import httpx
from src.credit_analyst_agent import compose_report, CreditRiskAnalystAgent, AgentContractError

S = {'probability_default': .2, 'model_version': 't05', 'label_at_threshold': 'baixo_risco'}
D = {'probability_default': .2, 'model_version': 't05', 'recommendation': 'revisao_manual',
     'reason_codes': ['PD_INTERMEDIARIA'], 'policy_id': 'demo', 'policy_version': '0.1.0', "human_review_required": True}
E = {'calibrated_probability_default': .2, 'model_version': 't05',
     'shap_contributions': [{'feature': 'loan_percent_income', 'shap_value': .14}]}


def test_grounded_report():
    report = compose_report(S, D, E)
    assert report['probability_default'] == .2
    assert report['human_review_required'] is True
    assert report['shap_factors_tree'][0]['direction'] == 'aumenta_risco'
    assert 'PD_INTERMEDIARIA' in report['summary']


def test_inconsistent_probabilities_rejected():
    with pytest.raises(AgentContractError, match='mismatch'):
        compose_report(S, {**D, 'probability_default': .4}, E)


def test_missing_explanations_rejected():
    with pytest.raises(AgentContractError):
        compose_report(S, D, {})


def test_calls_all_three_endpoints():
    paths = []
    def handler(request):
        paths.append(request.url.path)
        body = {'/credit/score': S, '/credit/decision': D, '/credit/explain': E}[request.url.path]
        return httpx.Response(200, json=body)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        report = CreditRiskAnalystAgent(client=client).analyze({'person_age': 30})
    assert paths == ['/credit/score', '/credit/decision', '/credit/explain']
    assert report['recommendation'] == 'revisao_manual'


def test_http_errors_propagate():
    with httpx.Client(transport=httpx.MockTransport(lambda req: httpx.Response(422))) as client:
        with pytest.raises(httpx.HTTPStatusError):
            CreditRiskAnalystAgent(client=client).analyze({'invalid': True})
