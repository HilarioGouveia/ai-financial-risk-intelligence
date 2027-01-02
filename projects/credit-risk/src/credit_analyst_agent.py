"""Deterministic, evidence-grounded Credit Risk Analyst Agent v0.2."""
import math
from datetime import datetime, timezone
from uuid import uuid4

import httpx


class AgentContractError(ValueError):
    pass


def _prob(data, *keys):
    for key in keys:
        if key in data and data[key] is not None:
            try:
                value = float(data[key])
            except (TypeError, ValueError) as exc:
                raise AgentContractError(f'Invalid probability: {key}') from exc
            if not math.isfinite(value) or not 0 <= value <= 1:
                raise AgentContractError(f'Invalid probability: {key}')
            return value
    raise AgentContractError(f'Missing probability: {keys}')


def compose_report(score, decision, explain, *, tolerance=1e-6):
    """Fail closed if source contracts disagree; do not invent justifications."""
    p = [_prob(score, 'probability_default'),
         _prob(decision, 'probability_default'),
         _prob(explain, 'calibrated_probability_default', 'probability_default')]
    if max(p) - min(p) > tolerance:
        raise AgentContractError('Probability mismatch across services')
    versions = [item.get('model_version') for item in (score, decision, explain)]
    if any(not isinstance(v, str) or not v for v in versions) or len(set(versions)) != 1:
        raise AgentContractError('Model version missing or inconsistent')
    review = decision.get('human_review_required')
    if review is not True:
        raise AgentContractError('Decision API must explicitly require human review')
    recommendation = decision.get('recommendation')
    if not isinstance(recommendation, str) or not recommendation:
        raise AgentContractError('Missing policy recommendation')
    reasons = decision.get('reason_codes')
    if not isinstance(reasons, list) or not all(isinstance(r, str) for r in reasons):
        raise AgentContractError('Invalid policy reason codes')
    contributions = explain.get('shap_contributions')
    if not isinstance(contributions, list):
        raise AgentContractError('Missing SHAP contributions')
    factors = []
    for item in contributions[:5]:
        if not isinstance(item, dict):
            raise AgentContractError('Invalid SHAP item')
        feature = item.get('feature') or item.get('feature_name')
        raw = item.get('shap_value', item.get('contribution'))
        if not isinstance(feature, str) or not feature or isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(raw):
            raise AgentContractError('Invalid SHAP feature/value')
        direction = item.get('direction')
        if direction is None:
            direction = 'aumenta_risco' if raw > 0 else 'reduz_risco' if raw < 0 else 'neutro'
        if direction not in ('aumenta_risco', 'reduz_risco', 'neutro'):
            raise AgentContractError('Unexpected SHAP direction')
        if (raw > 0 and direction != 'aumenta_risco') or (raw < 0 and direction != 'reduz_risco') or (raw == 0 and direction != 'neutro'):
            raise AgentContractError('SHAP direction/sign mismatch')
        factors.append({'feature': feature, 'shap_value': float(raw), 'direction': direction})

    # Preserve existing explanatory metadata without fabricating missing values.
    metadata_keys = ('shap_output_space', 'shap_space', 'shap_base_value',
                     'uncalibrated_tree_probability', 'explanation_note',
                     'shap_note', 'note', 'limitations')
    metadata = {key: explain[key] for key in metadata_keys if key in explain}
    return {
        'report_id': str(uuid4()),
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'probability_default': p[0],
        'risk_label': score.get('label_at_threshold'),
        'recommendation': recommendation,
        'reason_codes': reasons.copy(),
        'policy_id': decision.get('policy_id'),
        'policy_version': decision.get('policy_version'),
        'model_version': versions[0],
        'human_review_required': review,
        'shap_factors_tree': factors,
        'shap_metadata': metadata,
        'summary': (f'Probabilidade calibrada de inadimplência: {p[0]:.2%}. '
                    f'Recomendação demonstrativa: {recommendation}. '
                    f'Códigos da política: {", ".join(reasons) if reasons else "não informados"}. '
                    'Revisão humana obrigatória.'),
        'limitations': [
            'SHAP explica a árvore original, não diretamente a probabilidade calibrada.',
            'Contribuições SHAP não representam causalidade.',
            'Nenhuma concessão ou recusa automática de crédito é realizada.',
        ],
    }


class CreditRiskAnalystAgent:
    def __init__(self, base_url='http://127.0.0.1:8000', *, client=None, timeout=40.0):
        if base_url.rstrip('/') not in ('http://127.0.0.1:8000', 'http://localhost:8000'):
            raise ValueError('Only local API is permitted')
        self.base_url = base_url.rstrip('/')
        self.client = client
        self.timeout = timeout

    def analyze(self, applicant):
        if not isinstance(applicant, dict):
            raise TypeError('Applicant must be a dictionary')
        owned = self.client is None
        client = self.client or httpx.Client(timeout=self.timeout, trust_env=False)
        try:
            results = []
            for endpoint in ('/credit/score', '/credit/decision', '/credit/explain'):
                response = client.post(self.base_url + endpoint, json=applicant, timeout=self.timeout)
                response.raise_for_status()
                data = response.json()
                if not isinstance(data, dict):
                    raise AgentContractError('API returned non-object JSON')
                results.append(data)
            return compose_report(*results)
        finally:
            if owned:
                client.close()
