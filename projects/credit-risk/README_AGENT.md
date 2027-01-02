# Credit Risk Analyst Agent | MVP determinístico

Este agente não usa LLM e não decide concessão de crédito. Consome os três endpoints existentes e produz relatório rastreável. Não armazena dados do solicitante nem grava relatórios.

## Instalação
Copie `src/credit_analyst_agent.py` e `tests/test_credit_analyst_agent.py` para `projects/credit-risk/`.

## Testes
A partir de `projects/credit-risk`:
```powershell
uv run python -m pytest -q tests/test_credit_analyst_agent.py
uv run python -m pytest -q tests/
```

## Execução
Em um terminal, inicie a API com auditoria:
```powershell
uv run uvicorn src.credit_audit_api:app --host 127.0.0.1 --port 8000
```

Uso em Python, com o mesmo dicionário enviado ao `/credit/score`:
```python
from src.credit_analyst_agent import CreditRiskAnalystAgent
report = CreditRiskAnalystAgent().analyze(applicant)
print(report)
```

## Restrições
- `compose_report` rejeita divergência de probabilidade e versão de modelo.
- `human_review_required` é sempre verdadeiro.
- SHAP explica a árvore, não a probabilidade calibrada; não é causalidade.
- Timeout de 40 segundos para acomodar a latência observada de SHAP.
- O agente aceita apenas a API local em `127.0.0.1:8000` ou `localhost:8000`.
- Os nomes `feature`/`shap_value` devem corresponder ao JSON real de `/credit/explain`; ajuste o adaptador se o contrato for diferente.
- Não contém interface Streamlit nem endpoint novo; isso evita modificar os componentes já validados.
