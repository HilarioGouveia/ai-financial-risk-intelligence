# AI Financial Risk Intelligence

### AI Credit Decisioning Copilot | Credit Risk MVP

[![Credit Risk CI](https://github.com/HilarioGouveia/ai-financial-risk-intelligence/actions/workflows/credit-risk-ci.yml/badge.svg)](https://github.com/HilarioGouveia/ai-financial-risk-intelligence/actions/workflows/credit-risk-ci.yml)

> **MVP demonstrativo e local.** Não utilizar para concessão ou recusa real de crédito. As políticas são ilustrativas e toda recomendação exige revisão humana.

## Visão geral

O **AI Credit Decisioning Copilot** reúne engenharia de dados, Machine Learning, regras de política de crédito, explicabilidade e uma interface de análise assistida. O objetivo é apoiar a compreensão de uma previsão de inadimplência, sem delegar a decisão final ao modelo ou ao agente.

**Repositório:** [HilarioGouveia/ai-financial-risk-intelligence](https://github.com/HilarioGouveia/ai-financial-risk-intelligence)

## Funcionalidades do MVP

- **Credit Scoring:** pipeline T05 com probabilidade de inadimplência calibrada por isotônica.
- **Credit Decision Engine:** políticas demonstrativas configuráveis, recomendações e códigos de justificativa.
- **Explainable AI:** contribuições SHAP da árvore original, separadas da probabilidade calibrada.
- **Credit Risk Analyst Agent v0.2:** relatório determinístico, validação de consistência entre os três serviços e exigência explícita de revisão humana.
- **FastAPI:** endpoints HTTP para scoring, decisão e explicação.
- **Streamlit:** dashboard oficial com navegação nativa (`st.navigation`), Material Symbols, cards executivos, gráfico SHAP divergente, formulário recolhível e exportação JSON.
- **Auditoria SQLite:** registro de requisições, status HTTP, duração e identificadores, sem persistir o corpo financeiro da solicitação.
- **Monitoramento:** volume, taxa de erros, latências média/P50/P95 e métricas por endpoint.
- **Qualidade:** testes unitários, de contrato e integração ponta a ponta; workflows GitHub Actions.

## Arquitetura

```mermaid
flowchart TD
    U[Analista] --> S[Dashboard Streamlit]
    S --> A[Credit Risk Analyst Agent v0.2]
    A --> F[FastAPI local]
    F --> SC[Credit Scoring T05]
    F --> DE[Decision Engine]
    F --> EX[Explainable AI - SHAP]
    F --> AU[(Auditoria SQLite)]
    AU --> MO[Monitoramento operacional]
    A --> R[Relatório estruturado]
    R --> H[Revisão humana obrigatória]
```

O SHAP explica a saída **não calibrada** da árvore, não a transformação isotônica. As contribuições não são interpretações causais.

## Tecnologias

Python 3.11, `uv`, scikit-learn, FastAPI, Uvicorn, Pydantic, SHAP, Streamlit, Altair, SQLite, pytest e GitHub Actions.

## Estrutura principal

```text
ai-financial-risk-intelligence/
├── pyproject.toml
├── uv.lock
├── .github/workflows/
│   ├── credit-risk-ci.yml
│   └── credit-risk-e2e.yml
└── projects/
    └── credit-risk/
        ├── src/
        │   ├── credit_scoring_service.py
        │   ├── credit_decision_engine.py
        │   ├── credit_explain_api.py
        │   ├── credit_audit_api.py
        │   ├── credit_analyst_agent.py
        │   └── credit_monitoring.py
        ├── dashboard/
        │   └── app.py                  # Ponto de entrada oficial
        ├── tests/
        │   └── integration/
        └── artifacts/                  # Artefatos locais, não versionar
```

*Árvore resumida: outros módulos, configurações e testes permanecem no repositório.*

## Instalação e execução local

Pré-requisitos: Python 3.11, `uv` e artefato T05 disponível no caminho esperado pela aplicação.

```powershell
cd D:\Projects\ai-financial-risk-intelligence\projects\credit-risk
uv sync --frozen
```

**Terminal 1: API com auditoria**

```powershell
uv run uvicorn src.credit_audit_api:app --host 127.0.0.1 --port 8000
```

Documentação interativa: http://127.0.0.1:8000/docs

**Terminal 2: dashboard oficial**

```powershell
uv run streamlit run dashboard/app.py
```

Interface: http://localhost:8501

O arquivo `dashboard/app.py` é o **ponto de entrada oficial** após a consolidação da T12.2-C. As versões experimentais podem ser mantidas temporariamente para comparação, mas não são necessárias para a execução oficial.

### Endpoints principais

| Método | Endpoint | Função |
|---|---|---|
| GET | `/health` | Saúde do serviço |
| GET | `/model/info` | Informações do modelo |
| POST | `/credit/score` | Probabilidade de inadimplência |
| POST | `/credit/decision` | Recomendação segundo a política |
| POST | `/credit/explain` | Explicação SHAP |
| GET | `/docs` | Documentação OpenAPI |

## Qualidade e resultados

### Validação automatizada mais recente

Execução local informada após a consolidação do dashboard oficial:

```text
78 passed in 16.90s
```

| Evidência | Resultado |
|---|---|
| Suíte completa do Credit Risk | **78 testes aprovados** |
| Testes da consolidação do dashboard | **2 aprovados** |
| Falhas reportadas na última suíte | **0** |
| Inicialização do dashboard oficial | **Confirmada localmente** |
| Relatório JSON do Analyst Agent v0.2 | **Gerado e inspecionado** |

Os testes aprovados confirmam os comportamentos cobertos pela suíte. Não equivalem a homologação para produção, validação de segurança abrangente ou monitoramento de qualidade preditiva em operação real.

### Métricas experimentais de ML

Resultados históricos das etapas de modelagem, não de uma nova execução:

| Etapa | Métrica | Valor |
|---|---|---:|
| T04 | PR-AUC de validação cruzada | 0,8508 |
| T04 | PR-AUC de teste | 0,8529 |
| T04 | ROC-AUC de teste | 0,9124 |
| T04 | Recall de teste | 75,53% |
| T05 | Brier de validação isotônica | 0,06215 |
| T05 | Brier de teste | 0,06235 |
| T05 | Log Loss de teste | 0,22584 |
| T05 | PR-AUC de teste | 0,84391 |

### Testes locais

```powershell
uv run python -m pytest -q tests/
```

Para os testes de integração com o modelo real:

```powershell
uv run python -m pytest -q tests/integration/
```

Os testes E2E exigem o artefato T05. O workflow manual GitHub Actions recupera o modelo de uma release específica e verifica seu SHA-256 antes da execução.

## Relatório do analista

O Analyst Agent v0.2 combina três respostas, valida a consistência das probabilidades e versões e exige `human_review_required: true` da API de decisão. O relatório inclui:

- Probabilidade calibrada e classificação do modelo.
- Recomendação e códigos de política.
- Contribuições SHAP com direção original (`aumenta_risco`/`reduz_risco`).
- Metadados SHAP, versões do modelo e política e limitações metodológicas.
- Identificador e timestamp do relatório.

O relatório exportado não representa uma decisão automática de crédito.

## Auditoria, privacidade e limitações

- A auditoria local usa SQLite e registra metadados operacionais de chamadas HTTP.
- A aplicação não possui autenticação para exposição pública. Execute somente em ambiente local controlado.
- Não versionar `.env`, credenciais, dados pessoais, bancos SQLite nem artefatos `.joblib` sensíveis.
- SQLite não é uma trilha de auditoria imutável nem substitui controles regulatórios de produção.
- O monitoramento atual mede operações registradas, não disponibilidade externa, drift, fairness ou qualidade preditiva contínua.
- O modelo e as políticas devem passar por avaliações adicionais antes de qualquer aplicação financeira real.

## Roadmap

- [x] Credit Scoring, calibração e serviço reutilizável.
- [x] FastAPI, Decision Engine e SHAP.
- [x] Dashboard Streamlit e testes E2E.
- [x] Auditoria persistente e monitoramento básico.
- [x] Credit Risk Analyst Agent v0.2.
- [x] T12.2: navegação nativa, tema, cards, SHAP e dashboard oficial consolidado.
- [ ] Proteção de branches e governança de releases.
- [ ] Autenticação e controle de acesso.
- [ ] Monitoramento de drift e avaliação de qualidade do modelo.
- [ ] Evolução de Fraud Intelligence e agentes de investigação.

---

**Status:** MVP demonstrativo integrado e validado localmente com **78 testes automatizados aprovados**. Não homologado para concessão real de crédito.
