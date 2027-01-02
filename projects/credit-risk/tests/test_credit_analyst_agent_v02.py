import pytest
import httpx
from src.credit_analyst_agent import compose_report, CreditRiskAnalystAgent, AgentContractError

S = {'probability_default': .1308615, 'model_version': 'credit-risk-t05-isotonic-candidate'}
D = {'probability_default': .1308615, 'model_version': S['model_version'], 'human_review_required': True,
     'recommendation': 'revisao_manual', 'reason_codes': ['PD_INTERMEDIARIA']}
E = {'calibrated_probability_default': .1308615, 'model_version': S['model_version'],
     'shap_output_space': 'tree_probability', 'shap_base_value': .5,
     'uncalibrated_tree_probability': .3, 'explanation_note': 'Árvore original',
     'shap_contributions': [{'feature': 'loan_percent_income', 'shap_value': .1, 'direction': 'aumenta_risco'},
                            {'feature': 'loan_int_rate', 'shap_value': -.02, 'direction': 'reduz_risco'}]}


def test_preserves_metadata_and_directions():
    report = compose_report(S, D, E)
    assert report['human_review_required'] is True
    assert report['shap_metadata']['shap_base_value'] == .5
    assert report['shap_metadata']['explanation_note'] == 'Árvore original'
    assert [x['direction'] for x in report['shap_factors_tree']] == ['aumenta_risco', 'reduz_risco']
    assert report['shap_factors_tree'][0]['shap_value'] == .1

@pytest.mark.parametrize('value', [False, None, 'true', 1])
def test_human_review_must_be_explicit_true(value):
    with pytest.raises(AgentContractError, match='human review'):
        compose_report(S, {**D, 'human_review_required': value}, E)


def test_mismatch_rejected():
    with pytest.raises(AgentContractError, match='Probability mismatch'):
        compose_report({**S, 'probability_default': .5}, D, E)


def test_shap_direction_mismatch_rejected():
    bad = {**E, 'shap_contributions': [{'feature': 'x', 'shap_value': .1, 'direction': 'reduz_risco'}]}
    with pytest.raises(AgentContractError, match='direction/sign'):
        compose_report(S, D, bad)


def test_calls_all_services():
    paths = []
    def handler(req):
        paths.append(req.url.path)
        return httpx.Response(200, json={'/credit/score': S, '/credit/decision': D, '/credit/explain': E}[req.url.path])
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        report = CreditRiskAnalystAgent(client=client).analyze({'person_age': 30})
    assert len(paths) == 3 and report['human_review_required']
