"""T07: serviço de inferência independente de Streamlit/FastAPI.

Usa o pipeline T05 (pré-processamento + modelo calibrado) sem executar treino.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping
import math
import joblib
import pandas as pd
from src.config import ARTIFACTS_DIR, CATEGORICAL_COLS, NUMERIC_COLS

DEFAULT_MODEL_PATH = ARTIFACTS_DIR / 't05' / 't05_calibrated_pipeline.joblib'
REQUIRED = (
    'person_age', 'person_income', 'person_home_ownership', 'person_emp_length',
    'loan_intent', 'loan_grade', 'loan_amnt', 'loan_int_rate',
    'cb_person_default_on_file', 'cb_person_cred_hist_length',
)
CATEGORIES = {
    'person_home_ownership': {'RENT', 'OWN', 'MORTGAGE', 'OTHER'},
    'loan_intent': {'PERSONAL', 'EDUCATION', 'MEDICAL', 'VENTURE', 'DEBTCONSOLIDATION', 'HOMEIMPROVEMENT'},
    'loan_grade': set('ABCDEFG'),
    'cb_person_default_on_file': {'Y', 'N'},
}

class InputValidationError(ValueError):
    """Dados de solicitante inválidos."""

class ModelUnavailableError(RuntimeError):
    """Artefato de inferência ausente ou inválido."""

@dataclass(frozen=True)
class CreditScoreResult:
    probability_default: float
    probability_default_pct: float
    model_version: str
    label_at_threshold: str
    threshold: float
    input_features: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            'probability_default': self.probability_default,
            'probability_default_pct': self.probability_default_pct,
            'model_version': self.model_version,
            'label_at_threshold': self.label_at_threshold,
            'threshold': self.threshold,
            'input_features': dict(self.input_features),
        }


def validate_applicant(data: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(data, Mapping):
        raise InputValidationError('Solicitante deve ser um objeto com campos nomeados.')
    missing = [k for k in REQUIRED if k not in data or data[k] is None]
    if missing:
        raise InputValidationError('Campos obrigatórios ausentes: ' + ', '.join(missing))
    clean = {}
    for field in REQUIRED:
        if field in CATEGORIES:
            val = data[field]
            if not isinstance(val, str) or val.strip().upper() not in CATEGORIES[field]:
                raise InputValidationError(f'Categoria inválida em {field}.')
            clean[field] = val.strip().upper()
        else:
            if isinstance(data[field], bool):
                raise InputValidationError(f'{field} deve ser numérico.')
            try:
                val = float(data[field])
            except (TypeError, ValueError, OverflowError) as exc:
                raise InputValidationError(f'{field} deve ser numérico.') from exc
            if not math.isfinite(val):
                raise InputValidationError(f'{field} deve ser finito.')
            clean[field] = val
    if not (18 <= clean['person_age'] <= 80) or not clean['person_age'].is_integer():
        raise InputValidationError('person_age deve ser inteiro entre 18 e 80.')
    if clean['person_income'] <= 0 or clean['loan_amnt'] <= 0:
        raise InputValidationError('Renda e valor do empréstimo devem ser positivos.')
    if not (0 <= clean['person_emp_length'] <= clean['person_age'] - 14):
        raise InputValidationError('Tempo de emprego incompatível com idade.')
    if not (0 <= clean['cb_person_cred_hist_length'] <= clean['person_age'] - 14):
        raise InputValidationError('Histórico de crédito incompatível com idade.')
    if not clean['cb_person_cred_hist_length'].is_integer():
        raise InputValidationError('Histórico de crédito deve ser inteiro.')
    if not (0 < clean['loan_int_rate'] <= 100):
        raise InputValidationError('Taxa de juros fora do intervalo (0, 100].')
    clean['person_age'] = int(clean['person_age'])
    clean['cb_person_cred_hist_length'] = int(clean['cb_person_cred_hist_length'])
    clean['loan_percent_income'] = clean['loan_amnt'] / clean['person_income']
    return clean


class CreditScoringService:
    def __init__(self, model=None, model_path: Path | str = DEFAULT_MODEL_PATH,
                 threshold: float = 0.5, model_version: str = 'credit-risk-t05-isotonic-candidate'):
        if not 0 < threshold < 1:
            raise ValueError('threshold deve estar entre 0 e 1.')
        self._model = model
        self.model_path = Path(model_path)
        self.threshold = float(threshold)
        self.model_version = model_version

    def load(self):
        if self._model is None:
            if not self.model_path.is_file():
                raise ModelUnavailableError(f'Modelo não encontrado: {self.model_path}')
            try:
                # Carregar SOMENTE artefatos locais confiáveis, criados pelo projeto.
                self._model = joblib.load(self.model_path)
            except Exception as exc:
                raise ModelUnavailableError('Falha ao carregar o pipeline T05.') from exc
        if not hasattr(self._model, 'predict_proba'):
            raise ModelUnavailableError('Artefato não implementa predict_proba.')
        return self

    def score(self, applicant: Mapping[str, Any]) -> CreditScoreResult:
        clean = validate_applicant(applicant)
        self.load()
        frame = pd.DataFrame([clean])[list(NUMERIC_COLS) + list(CATEGORICAL_COLS)]
        probs = self._model.predict_proba(frame)
        if getattr(probs, 'shape', None) != (1, 2):
            raise ModelUnavailableError('Saída do modelo deve ter formato (1, 2).')
        prob = float(probs[0, 1])
        if not math.isfinite(prob) or not 0 <= prob <= 1:
            raise ModelUnavailableError('Probabilidade inválida retornada pelo modelo.')
        return CreditScoreResult(
            probability_default=prob,
            probability_default_pct=round(prob * 100, 2),
            model_version=self.model_version,
            label_at_threshold='alto_risco' if prob >= self.threshold else 'baixo_risco',
            threshold=self.threshold,
            input_features=clean,
        )

    def predict_probabilities(self, frame: pd.DataFrame):
        """Return calibrated T05 probabilities for an ordered feature batch."""
        if not isinstance(frame, pd.DataFrame) or frame.empty:
            raise InputValidationError('Lote de scoring deve ser um DataFrame não vazio.')
        features = list(NUMERIC_COLS) + list(CATEGORICAL_COLS)
        if list(frame.columns) != features:
            raise InputValidationError('Features do lote devem corresponder ao contrato T05 em ordem.')
        self.load()
        probabilities = self._model.predict_proba(frame.loc[:, features])
        if getattr(probabilities, 'shape', None) != (len(frame), 2):
            raise ModelUnavailableError('Saída do modelo deve ter formato (n, 2).')
        values = probabilities[:, 1]
        if any(not math.isfinite(float(value)) or not 0 <= float(value) <= 1 for value in values):
            raise ModelUnavailableError('Probabilidade inválida retornada pelo modelo.')
        return values
