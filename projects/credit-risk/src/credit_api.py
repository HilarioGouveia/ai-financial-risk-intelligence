"""T08: API HTTP local para Credit Scoring. Não toma decisões de concessão."""
from contextlib import asynccontextmanager
from typing import Callable, Literal
import logging
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from src.credit_scoring_service import (
    CreditScoringService, InputValidationError, ModelUnavailableError,
)

logger = logging.getLogger(__name__)

class CreditApplication(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    person_age: int = Field(ge=18, le=80)
    person_income: float = Field(gt=0)
    person_home_ownership: Literal['RENT','OWN','MORTGAGE','OTHER']
    person_emp_length: float = Field(ge=0)
    loan_intent: Literal['PERSONAL','EDUCATION','MEDICAL','VENTURE','DEBTCONSOLIDATION','HOMEIMPROVEMENT']
    loan_grade: Literal['A','B','C','D','E','F','G']
    loan_amnt: float = Field(gt=0)
    loan_int_rate: float = Field(gt=0, le=100)
    cb_person_default_on_file: Literal['Y','N']
    cb_person_cred_hist_length: int = Field(ge=0)

class CreditScoreResponse(BaseModel):
    probability_default: float = Field(ge=0, le=1)
    probability_default_pct: float = Field(ge=0, le=100)
    model_version: str
    label_at_threshold: Literal['alto_risco','baixo_risco']
    threshold: float = Field(gt=0, lt=1)

class HealthResponse(BaseModel):
    status: str

class ModelInfoResponse(BaseModel):
    model_version: str
    threshold: float
    status: str
    note: str


def create_app(service_factory: Callable[[], CreditScoringService] = CreditScoringService) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Uma carga por processo, antes de receber requisições.
        service = service_factory()
        service.load()
        app.state.scoring_service = service
        yield
        app.state.scoring_service = None

    app = FastAPI(
        title='AI Credit Decisioning Copilot - Credit Scoring API',
        description='MVP local: score de inadimplência, sem aprovação automática de crédito.',
        version='0.1.0',
        lifespan=lifespan,
    )

    @app.get('/health', response_model=HealthResponse, tags=['Operação'])
    def health(request: Request):
        return {'status': 'ok' if getattr(request.app.state, 'scoring_service', None) else 'unavailable'}

    @app.get('/model/info', response_model=ModelInfoResponse, tags=['Modelo'])
    def model_info(request: Request):
        service = getattr(request.app.state, 'scoring_service', None)
        if service is None:
            raise HTTPException(status_code=503, detail='Modelo indisponível')
        return {
            'model_version': service.model_version,
            'threshold': service.threshold,
            'status': 'candidate',
            'note': 'Classificação técnica; não representa decisão de concessão.',
        }

    @app.post('/credit/score', response_model=CreditScoreResponse, tags=['Credit Scoring'])
    def credit_score(application: CreditApplication, request: Request):
        service = getattr(request.app.state, 'scoring_service', None)
        if service is None:
            raise HTTPException(status_code=503, detail='Modelo indisponível')
        try:
            result = service.score(application.model_dump())
        except InputValidationError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except ModelUnavailableError as exc:
            logger.exception('Erro de inferência')
            raise HTTPException(status_code=503, detail='Serviço de scoring indisponível') from exc
        except Exception as exc:
            logger.exception('Erro inesperado de inferência')
            raise HTTPException(status_code=500, detail='Erro interno de scoring') from exc
        # Não expõe input_features para evitar devolver dados financeiros pessoais.
        return CreditScoreResponse(**{
            'probability_default': result.probability_default,
            'probability_default_pct': result.probability_default_pct,
            'model_version': result.model_version,
            'label_at_threshold': result.label_at_threshold,
            'threshold': result.threshold,
        })

    return app

app = create_app()
