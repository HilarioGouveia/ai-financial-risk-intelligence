"""T10: SHAP local para a árvore base; score calibrado permanece separado."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Mapping
import math
import numpy as np
import pandas as pd
from src.config import CATEGORICAL_COLS, NUMERIC_COLS
from src.credit_scoring_service import CreditScoringService, ModelUnavailableError, validate_applicant

class ExplanationUnavailableError(RuntimeError):
    pass

@dataclass(frozen=True)
class FeatureContribution:
    feature: str
    shap_value: float
    direction: str

    def to_dict(self):
        return {'feature': self.feature, 'shap_value': self.shap_value, 'direction': self.direction}

class CreditExplanationService:
    def __init__(self, scoring_service: CreditScoringService):
        self.scoring = scoring_service
        self._tree_pipeline = None
        self._explainer = None

    def load(self):
        self.scoring.load()
        calibrated = self.scoring._model
        # T05 usa CalibratedClassifierCV(ensemble=False), portanto um classificador base.
        fitted = getattr(calibrated, 'calibrated_classifiers_', None)
        if not fitted or len(fitted) != 1:
            raise ExplanationUnavailableError('T10 requer T05 com ensemble=False e um único estimador base.')
        pipeline = getattr(fitted[0], 'estimator', None)
        if pipeline is None or not hasattr(pipeline, 'named_steps'):
            raise ExplanationUnavailableError('Pipeline base não encontrado no calibrador.')
        if 'prep' not in pipeline.named_steps or 'model' not in pipeline.named_steps:
            raise ExplanationUnavailableError('Pipeline T05 incompatível com explicação SHAP.')
        tree = pipeline.named_steps['model']
        from sklearn.tree import DecisionTreeClassifier
        if not isinstance(tree, DecisionTreeClassifier):
            raise ExplanationUnavailableError('T10 suporta somente DecisionTreeClassifier.')
        try:
            import shap
            self._explainer = shap.TreeExplainer(tree, feature_perturbation='tree_path_dependent')
        except Exception as exc:
            raise ExplanationUnavailableError('Não foi possível inicializar SHAP.') from exc
        self._tree_pipeline = pipeline
        return self

    def explain(self, applicant: Mapping[str, Any], top_n: int = 5) -> dict[str, Any]:
        if not isinstance(top_n, int) or isinstance(top_n, bool) or not 1 <= top_n <= 30:
            raise ValueError('top_n deve ser inteiro de 1 a 30.')
        clean = validate_applicant(applicant)
        if self._explainer is None:
            self.load()
        X = pd.DataFrame([clean])[list(NUMERIC_COLS) + list(CATEGORICAL_COLS)]
        prep = self._tree_pipeline.named_steps['prep']
        tree = self._tree_pipeline.named_steps['model']
        transformed = prep.transform(X)
        try:
            values = self._explainer.shap_values(transformed)
            if isinstance(values, list):
                contrib = np.asarray(values[1])[0]
                expected = float(np.asarray(self._explainer.expected_value)[1])
            else:
                arr = np.asarray(values)
                if arr.ndim == 3 and arr.shape[2] == 2:
                    contrib = arr[0, :, 1]
                    expected = float(np.asarray(self._explainer.expected_value)[1])
                else:
                    raise ExplanationUnavailableError('Formato SHAP inesperado para classificador binário.')
            raw_pd = float(tree.predict_proba(transformed)[0, 1])
            reconstructed = float(expected + np.sum(contrib))
            if not np.isfinite(contrib).all() or not math.isclose(raw_pd, reconstructed, abs_tol=1e-5):
                raise ExplanationUnavailableError('Falha de aditividade SHAP para árvore base.')
            names = list(transformed.columns)
            ranked = sorted(zip(names, contrib), key=lambda pair: abs(pair[1]), reverse=True)[:top_n]
            contributions = [FeatureContribution(
                feature=name, shap_value=float(value),
                direction='aumenta_risco' if value > 0 else 'reduz_risco' if value < 0 else 'neutro'
            ).to_dict() for name, value in ranked]
            score = self.scoring.score(applicant)
        except ExplanationUnavailableError:
            raise
        except Exception as exc:
            raise ExplanationUnavailableError('Falha ao calcular explicação SHAP.') from exc
        return {
            'calibrated_probability_default': score.probability_default,
            'uncalibrated_tree_probability': raw_pd,
            'shap_base_value': expected,
            'shap_output_space': 'uncalibrated_tree_probability',
            'shap_contributions': contributions,
            'model_version': score.model_version,
            'explanation_note': 'SHAP explica a árvore base, não a transformação isotônica. Não indica causalidade.',
        }
