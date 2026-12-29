"""Extensão T10 da API T09; não altera endpoints existentes."""
import logging
from fastapi import APIRouter, HTTPException, Request, Query
from pydantic import BaseModel, Field
from src.credit_decision_api import create_decision_app
from src.credit_api import CreditApplication
from src.credit_explainability import CreditExplanationService, ExplanationUnavailableError
from src.credit_scoring_service import InputValidationError, ModelUnavailableError

logger = logging.getLogger(__name__)

class ContributionResponse(BaseModel):
    feature: str
    shap_value: float
    direction: str

class ExplanationResponse(BaseModel):
    calibrated_probability_default: float = Field(ge=0, le=1)
    uncalibrated_tree_probability: float = Field(ge=0, le=1)
    shap_base_value: float
    shap_output_space: str
    shap_contributions: list[ContributionResponse]
    model_version: str
    explanation_note: str

router = APIRouter(tags=['Explainable AI'])

@router.post('/credit/explain', response_model=ExplanationResponse)
def explain_credit(application: CreditApplication, request: Request, top_n: int = Query(5, ge=1, le=30)):
    service = getattr(request.app.state, 'explanation_service', None)
    if service is None:
        raise HTTPException(503, detail='Explicabilidade indisponível')
    try:
        return service.explain(application.model_dump(), top_n=top_n)
    except (InputValidationError, ValueError) as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    except (ExplanationUnavailableError, ModelUnavailableError) as exc:
        logger.warning('Explicação indisponível: %s', type(exc).__name__)
        raise HTTPException(503, detail='Explicabilidade indisponível') from exc


def create_explain_app(service_factory=None, policy=None, explanation_factory=None):
    from src.credit_scoring_service import CreditScoringService
    app = create_decision_app(service_factory or CreditScoringService, policy=policy)
    # A explicação só é criada no primeiro uso; evita custo no startup de scoring.
    @app.middleware('http')
    async def bind_explainer(request: Request, call_next):
        if request.url.path == '/credit/explain' and not getattr(app.state, 'explanation_service', None):
            scoring = getattr(app.state, 'scoring_service', None)
            if scoring is not None:
                app.state.explanation_service = (explanation_factory(scoring) if explanation_factory
                                                  else CreditExplanationService(scoring))
        return await call_next(request)
    app.include_router(router)
    return app

app = create_explain_app()
