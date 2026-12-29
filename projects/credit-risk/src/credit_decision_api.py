"""T09: extensão da API T08, sem alterar src.credit_api."""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from src.credit_api import create_app, CreditApplication
from src.credit_scoring_service import InputValidationError, ModelUnavailableError
from src.credit_decision_engine import CreditDecisionEngine, CreditPolicy, PolicyError

class DecisionResponse(BaseModel):
    recommendation: str
    reason_codes: list[str]
    policy_id: str
    policy_version: str
    probability_default: float = Field(ge=0, le=1)
    human_review_required: bool
    model_version: str

router = APIRouter(tags=['Credit Decision Engine'])

@router.post('/credit/decision', response_model=DecisionResponse)
def credit_decision(application: CreditApplication, request: Request):
    service = getattr(request.app.state, 'scoring_service', None)
    if service is None:
        raise HTTPException(status_code=503, detail='Modelo indisponível')
    try:
        applicant = application.model_dump()
        score = service.score(applicant)
        engine = request.app.state.decision_engine
        result = engine.evaluate(score.probability_default, applicant)
    except (InputValidationError, PolicyError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail='Serviço de scoring indisponível') from exc
    return DecisionResponse(**result.to_dict(), model_version=score.model_version)


def create_decision_app(service_factory=None, policy=None):
    from src.credit_scoring_service import CreditScoringService
    app = create_app(service_factory or CreditScoringService)
    app.state.decision_engine = CreditDecisionEngine(policy or CreditPolicy.from_file())
    app.include_router(router)
    return app

app = create_decision_app()
