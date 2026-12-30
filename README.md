# AI Credit Decisioning Copilot

**MVP 1 do AI Financial Risk Intelligence** | Credit Risk • Machine Learning • FastAPI • Streamlit • Explainable AI

> **Status: MVP funcional e validado localmente.** Solução demonstrativa, não homologada para concessão real de crédito. Todas as recomendações exigem revisão humana.

## Visão geral

O AI Credit Decisioning Copilot transforma um projeto de estudo de risco de crédito em uma aplicação de ponta a ponta. A interface Streamlit envia os dados de uma solicitação a uma API FastAPI, que disponibiliza três capacidades independentes:

1. **Credit Scoring:** probabilidade estimada de inadimplência com modelo calibrado.
2. **Credit Decision Engine:** recomendações geradas por políticas demonstrativas configuráveis.
3. **Explainable AI:** contribuições SHAP para a árvore de decisão original.

O dashboard **não executa treinamento** e **não carrega o modelo diretamente**: consome os endpoints HTTP locais.

## Principais funcionalidades

- Pipeline de dados com arquitetura Medallion: Bronze, Silver e Gold.
- Pré-processamento com transformações ajustadas somente no treino.
- Comparação de estratégias de desbalanceamento.
- Seleção de hiperparâmetros por validação cruzada estratificada.
- Modelo Decision Tree com `class_weight="balanced"`.
- Calibração de probabilidades por Isotonic Regression.
- Serviço reutilizável de inferência e API FastAPI.
- Motor de decisão com políticas JSON versionadas.
- Explicações SHAP locais para a árvore base.
- Dashboard Streamlit integrado com formulário, score, recomendação e gráfico SHAP.
- Suíte de testes unitários, de contrato e de integração E2E.

## Arquitetura

```mermaid
flowchart TB
    UI["Streamlit Dashboard"] --> API["FastAPI"]
    API --> SCORE["Credit Scoring Service"]
    API --> DECISION["Credit Decision Engine"]
    API --> XAI["SHAP Explainability Service"]
    SCORE --> CAL["Pipeline T05: pré-processamento + Decision Tree + Isotonic"]
    DECISION --> POLICY["Políticas JSON demonstrativas"]
    XAI --> TREE["Árvore base não calibrada"]
    CAL -.-> TREE
    DATA["Bronze / Silver / Gold"] --> TRAIN["Treinamento e validação offline"]
    TRAIN -. "artefato Joblib" .-> CAL
```

**Separação essencial:** o score calibrado é usado para a classificação técnica e a recomendação. O SHAP explica a **árvore antes da calibração isotônica**. As justificativas das políticas são apresentadas separadamente.

## Stack tecnológica

| Camada | Tecnologias |
|---|---|
| Linguagem e ambiente | Python 3.11, uv |
| Dados | Pandas, NumPy, PyArrow |
| Machine Learning | Scikit-learn, imbalanced-learn |
| Calibração | CalibratedClassifierCV, Isotonic Regression |
| Explicabilidade | SHAP |
| Backend | FastAPI, Uvicorn, Pydantic |
| Frontend | Streamlit |
| Integração HTTP | HTTPX |
| Testes | Pytest, TestClient, MockTransport |
| Persistência do modelo | Joblib |

## Estrutura do projeto

```text
ai-financial-risk-intelligence/
├── README.md
├── pyproject.toml
├── uv.lock
├── projects/
│   ├── credit-risk/
│   │   ├── config/credit_policy_demo.json
│   │   ├── data/
│   │   ├── src/
│   │   │   ├── fase1_eda.py ... fase7_inferencia.py
│   │   │   ├── credit_scoring_service.py
│   │   │   ├── credit_api.py
│   │   │   ├── credit_decision_engine.py
│   │   │   ├── credit_decision_api.py
│   │   │   ├── credit_explainability.py
│   │   │   └── credit_explain_api.py
│   │   ├── dashboard/
│   │   │   ├── app.py
│   │   │   └── api_client.py
│   │   ├── experiments/
│   │   ├── tests/
│   │   │   └── integration/
│   │   │       ├── test_e2e_credit.py
│   │   │       └── test_dashboard_to_api.py
│   │   └── artifacts/t05/t05_calibrated_pipeline.joblib
│   └── fraud-detection/  # evolução planejada
└── docs/
```

> `uv.lock` e o modelo `.joblib` são gerados localmente. Artefatos treinados e datasets não precisam ser versionados no Git.

## Instalação e reprodução

**Pré-requisitos:** Python 3.11, uv e modelo T05 gerado localmente.

Na raiz do repositório:

```powershell
uv python install 3.11
uv sync --locked --all-packages --group dev
```

Se o `uv.lock` ainda não existir, execute `uv lock` antes de sincronizar. As dependências do Credit Risk devem incluir `fastapi`, `uvicorn`, `httpx`, `shap` e `streamlit`.

## Executar localmente

Abra dois terminais PowerShell em `projects/credit-risk`.

**Terminal 1: API completa**

```powershell
uv run uvicorn src.credit_explain_api:app --host 127.0.0.1 --port 8000
```

Documentação OpenAPI: http://127.0.0.1:8000/docs

**Terminal 2: Dashboard**

```powershell
uv run streamlit run dashboard/app.py
```

Acesse o endereço local exibido pelo Streamlit, normalmente http://localhost:8501. Clique em **Verificar conexão** e depois em **Analisar solicitação**, usando dados de demonstração.

> Se o Streamlit apresentar `ModuleNotFoundError: No module named 'dashboard'`, utilize `from api_client import CreditAPIClient, DashboardAPIError` no `dashboard/app.py`.

## Endpoints

| Método | Endpoint | Finalidade |
|---|---|---|
| GET | `/health` | Disponibilidade do serviço |
| GET | `/model/info` | Informações do modelo |
| POST | `/credit/score` | Probabilidade calibrada e classificação |
| POST | `/credit/decision` | Recomendação e regras acionadas |
| POST | `/credit/explain?top_n=5` | Contribuições SHAP da árvore base |

Exemplo de payload para os endpoints POST:

```json
{
  "person_age": 30,
  "person_income": 55000.0,
  "person_home_ownership": "RENT",
  "person_emp_length": 5.0,
  "loan_intent": "EDUCATION",
  "loan_grade": "B",
  "loan_amnt": 10000.0,
  "loan_int_rate": 10.5,
  "cb_person_default_on_file": "N",
  "cb_person_cred_hist_length": 5
}
```

## Modelo e métricas experimentais

O candidato selecionado na T04 foi **Decision Tree + Class Weight**, com `max_depth=9`, `min_samples_leaf=10`, validação cruzada estratificada de cinco folds e seleção por PR-AUC. A T05 selecionou **Isotonic Regression** pela métrica Brier Score em validação.

| Experimento | Métrica | Resultado |
|---|---|---:|
| T04, validação cruzada | PR-AUC média | 0,8508 |
| T04, teste | PR-AUC | 0,8529 |
| T04, teste | ROC-AUC | 0,9124 |
| T04, teste | Recall | 75,53% |
| T05, validação isotônica | Brier Score | 0,06215 |
| T05, teste isotônico | Brier Score | 0,06235 |
| T05, teste isotônico | Log Loss | 0,22584 |
| T05, teste isotônico | PR-AUC | 0,84391 |

Esses resultados foram obtidos durante o desenvolvimento e **não representam validação externa inédita**. O dataset já havia sido explorado em experimentos anteriores; ainda é necessária avaliação com dados externos ou temporais.

## Qualidade e testes

### ✅ Última execução local informada

| Suíte | Resultado | Observação |
|---|---|---|
| Integração E2E (`tests/integration/`) | **4 passed** | 4 warnings |
| Suíte completa (`tests/`) | **49 passed** | 4 warnings |

Os testes de integração verificaram:

- Comunicação do cliente HTTP com a API FastAPI.
- Scoring com o artefato real T05.
- Recomendação do Decision Engine.
- SHAP com o modelo real.
- Consistência da probabilidade calibrada entre os três endpoints.
- Rejeição de entradas inválidas e disponibilidade das rotas OpenAPI.
- Ausência de dados brutos do solicitante nas respostas.

**Comandos de reprodução:**

```powershell
cd projects/credit-risk
uv run python -m pytest -q tests/integration/
uv run python -m pytest -q tests/
```

**Avisos conhecidos, não bloqueantes na execução informada:**

1. `StarletteDeprecationWarning`: uso de `httpx` pelo `starlette.testclient`, com recomendação de migração para `httpx2`.
2. Três `PendingDeprecationWarning` em `shap.plots.colors` relacionados a funções de configuração de cores do Matplotlib (`set_bad`, `set_over` e `set_under`).

Esses avisos permanecem registrados como dívida técnica para revisão de dependências. **Os 49 testes passaram, mas isso não equivale a homologação para produção.**

## Políticas e explicabilidade

As políticas são **fictícias**, configuradas em `credit_policy_demo.json`:

| Probabilidade estimada | Recomendação ilustrativa |
|---|---|
| Até 10% | Aprovação recomendada |
| Acima de 10% até 35% | Revisão manual |
| Acima de 35% | Recusa recomendada |

Regras adicionais podem encaminhar para revisão quando a relação valor/renda ultrapassa o limite demonstrativo ou existe histórico anterior de inadimplência. **A decisão final permanece humana.**

O SHAP descreve a contribuição das variáveis para a **probabilidade da árvore não calibrada**, não para a probabilidade após Isotonic Regression. As explicações não são causais nem justificativas regulatórias automáticas.

## Segurança e limitações

- **Uso demonstrativo local:** não expor os endpoints publicamente.
- Não utilizar dados financeiros pessoais reais sem controles apropriados.
- Ainda não há autenticação, autorização, auditoria persistente, rate limiting ou gestão formal de decisões humanas.
- Validar a disponibilidade de `loan_grade` e `loan_int_rate` no momento real do scoring.
- Revisar equidade, privacidade, estabilidade do modelo e calibração em novos dados.
- Não carregar arquivos `.joblib` de fontes não confiáveis.
- Os testes E2E verificam contratos e integração, não desempenho em produção, interface visual automatizada ou conformidade regulatória.

## Roadmap

- [x] MVP 1: Credit Scoring, Decision Engine, SHAP e Streamlit.
- [x] Testes E2E com modelo real: **49 testes aprovados na suíte completa**.
- [ ] CI com GitHub Actions.
- [ ] Auditoria persistente e monitoramento básico.
- [ ] Credit Risk Analyst Agent.
- [ ] Fraud Intelligence.
- [ ] Empacotamento Docker e implantação segura.

## Status

**MVP 1 funcional e validado localmente.** O projeto demonstra engenharia de dados, Machine Learning, calibração, APIs, explicabilidade e testes integrados. **Não está homologado para decisões reais de crédito.**
