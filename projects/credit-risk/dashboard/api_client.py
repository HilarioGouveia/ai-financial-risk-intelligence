"""Cliente HTTP independente do Streamlit para API T10 (localhost)."""
from __future__ import annotations
from dataclasses import dataclass
from urllib.parse import urlsplit
import httpx

DEFAULT_BASE_URL = 'http://127.0.0.1:8000'

class DashboardAPIError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def validate_base_url(base_url: str) -> str:
    parsed = urlsplit(base_url)
    if parsed.scheme != 'http' or parsed.hostname not in ('127.0.0.1', 'localhost') or parsed.username or parsed.password or parsed.path not in ('', '/') or parsed.query or parsed.fragment:
        raise ValueError('A API do MVP deve estar em http://127.0.0.1 ou http://localhost.')
    return base_url.rstrip('/')

@dataclass
class CreditAPIClient:
    base_url: str = DEFAULT_BASE_URL
    timeout: float = 15.0
    transport: httpx.BaseTransport | None = None

    def __post_init__(self):
        self.base_url = validate_base_url(self.base_url)
        if not 0 < self.timeout <= 120:
            raise ValueError('Timeout inválido.')

    def _request(self, method: str, path: str, payload=None, params=None) -> dict:
        try:
            with httpx.Client(base_url=self.base_url, timeout=self.timeout, transport=self.transport, trust_env=False) as client:
                response = client.request(method, path, json=payload, params=params)
            response.raise_for_status()
            body = response.json()
            if not isinstance(body, dict):
                raise DashboardAPIError('Resposta da API em formato inesperado.')
            return body
        except httpx.HTTPStatusError as exc:
            # Não exibir payload nem detalhes de validação contendo dados do cliente.
            code = exc.response.status_code
            raise DashboardAPIError(f'API retornou HTTP {code}. Verifique os campos e o serviço.', code) from exc
        except (httpx.RequestError, ValueError) as exc:
            raise DashboardAPIError('Não foi possível consultar a API local.') from exc

    def health(self):
        return self._request('GET', '/health')

    def model_info(self):
        return self._request('GET', '/model/info')

    def analyze(self, applicant: dict, top_n: int = 5) -> dict:
        if not isinstance(top_n, int) or not 1 <= top_n <= 30:
            raise ValueError('top_n deve estar entre 1 e 30.')
        score = self._request('POST', '/credit/score', payload=applicant)
        decision = self._request('POST', '/credit/decision', payload=applicant)
        try:
            explanation = self._request('POST', '/credit/explain', payload=applicant, params={'top_n': top_n})
            explanation_error = None
        except DashboardAPIError as exc:
            # Scoring e decisão permanecem disponíveis se SHAP falhar.
            explanation = None
            explanation_error = str(exc)
        if abs(float(score['probability_default']) - float(decision['probability_default'])) > 1e-8:
            raise DashboardAPIError('Scores inconsistentes entre serviços. Análise não exibida.')
        if explanation is not None and abs(float(score['probability_default']) - float(explanation['calibrated_probability_default'])) > 1e-8:
            raise DashboardAPIError('Score inconsistente na explicabilidade. Análise não exibida.')
        return {'score': score, 'decision': decision, 'explanation': explanation, 'explanation_error': explanation_error}
