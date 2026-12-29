"""T09: motor determinístico de políticas de crédito, sem decisão automática final."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping
import json
import math

DEFAULT_POLICY_PATH = Path(__file__).resolve().parent.parent / 'config' / 'credit_policy_demo.json'

class PolicyError(ValueError):
    pass

@dataclass(frozen=True)
class CreditPolicy:
    policy_id: str
    policy_version: str
    approval_max_pd: float
    review_max_pd: float
    max_loan_to_annual_income: float
    manual_review_if_previous_default: bool

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> 'CreditPolicy':
        try:
            policy = cls(**{name: raw[name] for name in cls.__dataclass_fields__})
        except (KeyError, TypeError, ValueError) as exc:
            raise PolicyError('Contrato de política inválido.') from exc
        if not policy.policy_id or not policy.policy_version:
            raise PolicyError('ID e versão da política são obrigatórios.')
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)
               for v in (policy.approval_max_pd, policy.review_max_pd, policy.max_loan_to_annual_income)):
            raise PolicyError('Limiares devem ser numéricos e finitos.')
        if not (0 <= policy.approval_max_pd < policy.review_max_pd <= 1):
            raise PolicyError('Limiares de PD inconsistentes.')
        if not (0 < policy.max_loan_to_annual_income <= 1):
            raise PolicyError('Limite de empréstimo/renda deve estar em (0,1].')
        if not isinstance(policy.manual_review_if_previous_default, bool):
            raise PolicyError('manual_review_if_previous_default deve ser booleano.')
        return policy

    @classmethod
    def from_file(cls, path: Path | str = DEFAULT_POLICY_PATH) -> 'CreditPolicy':
        return cls.from_dict(json.loads(Path(path).read_text(encoding='utf-8')))

@dataclass(frozen=True)
class DecisionRecommendation:
    recommendation: str
    reason_codes: tuple[str, ...]
    policy_id: str
    policy_version: str
    probability_default: float
    human_review_required: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            'recommendation': self.recommendation,
            'reason_codes': list(self.reason_codes),
            'policy_id': self.policy_id,
            'policy_version': self.policy_version,
            'probability_default': self.probability_default,
            'human_review_required': self.human_review_required,
        }

class CreditDecisionEngine:
    def __init__(self, policy: CreditPolicy):
        self.policy = policy

    def evaluate(self, probability_default: float, applicant: Mapping[str, Any]) -> DecisionRecommendation:
        try:
            pd = float(probability_default)
            amount = float(applicant['loan_amnt'])
            income = float(applicant['person_income'])
            previous = applicant['cb_person_default_on_file']
        except (KeyError, ValueError, TypeError, OverflowError) as exc:
            raise PolicyError('Dados insuficientes para avaliar política.') from exc
        if not math.isfinite(pd) or not 0 <= pd <= 1:
            raise PolicyError('Probabilidade inválida.')
        if not math.isfinite(amount) or not math.isfinite(income) or amount <= 0 or income <= 0:
            raise PolicyError('Renda e empréstimo devem ser positivos e finitos.')
        if previous not in ('Y', 'N'):
            raise PolicyError('Histórico anterior inválido.')
        reasons = []
        if pd <= self.policy.approval_max_pd:
            recommendation = 'aprovacao_recomendada'
            reasons.append('PD_BAIXA')
        elif pd <= self.policy.review_max_pd:
            recommendation = 'revisao_manual'
            reasons.append('PD_INTERMEDIARIA')
        else:
            recommendation = 'recusa_recomendada'
            reasons.append('PD_ALTA')
        if amount / income > self.policy.max_loan_to_annual_income:
            reasons.append('VALOR_RENDA_ACIMA_LIMITE')
        if self.policy.manual_review_if_previous_default and previous == 'Y':
            reasons.append('HISTORICO_INADIMPLENCIA')
        # Bloqueios de elegibilidade não são convertidos em recusa automática.
        # Se há risco adicional, a recomendação favorável vira revisão manual.
        if recommendation == 'aprovacao_recomendada' and len(reasons) > 1:
            recommendation = 'revisao_manual'
        return DecisionRecommendation(
            recommendation=recommendation,
            reason_codes=tuple(reasons),
            policy_id=self.policy.policy_id,
            policy_version=self.policy.policy_version,
            probability_default=pd,
            human_review_required=True,
        )
