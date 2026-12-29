# AI Credit Decisioning Copilot

**MVP de análise de risco de crédito com Machine Learning, probabilidades calibradas, motor de políticas e explicabilidade SHAP.**

> **Status:** MVP demonstrativo validado localmente. Não é um sistema homologado para concessão de crédito e não deve ser utilizado com dados pessoais reais sem controles adicionais.

## Visão geral

O **AI Credit Decisioning Copilot** transforma um estudo de risco de crédito em uma aplicação de ponta a ponta. Um analista preenche os dados de uma solicitação no Streamlit, que consulta uma API FastAPI para obter a probabilidade estimada de inadimplência, uma recomendação de política e as contribuições SHAP da árvore de decisão.

O projeto mantém separadas três responsabilidades:

- **Credit Scoring:** estima a probabilidade de inadimplência com um modelo calibrado.
- **Credit Decision Engine:** aplica regras demonstrativas, versionadas e determinísticas.
- **Explainable AI:** explica a previsão da árvore base, sem atribuir à calibração ou às regras efeitos que não possuem.

**Nenhuma recomendação equivale a uma decisão automática de crédito.** Todas exigem revisão humana.

## Funcionalidades

- Pipeline de dados em arquitetura **Medallion** (Bronze, Silver e Gold).
- Pré-processamento com separação treino/teste e transformações ajustadas no treino.
- Comparação de estratégias de desbalanceamento e seleção por validação cruzada.
- **Decision Tree** com `class_weight="balanced"`, `max_depth=9` e `min_samples_leaf=10`.
- Calibração de probabilidades por **Isotonic Regression**.
- Serviço reutilizável de inferência e endpoints FastAPI.
- Motor de decisão com políticas configuráveis em JSON.
- Explicações locais com **SHAP** para a árvore base.
- Dashboard Streamlit integrado à API, com formulário, score, recomendação e gráfico de contribuições.
- Testes automatizados com Pytest.

## Arquitetura

```mermaid
flowchart TB
    UI["Streamlit: formulário e resultados"] --> HTTP["FastAPI"]
    HTTP --> SCORE["CreditScoringService"]
    HTTP --> DECISION["CreditDecisionEngine"]
    HTTP --> XAI["CreditExplanationService"]
    SCORE --> MODEL["Pipeline T05: pré-processamento + árvore + calibração isotônica"]
    DECISION --> POLICY["Política JSON demonstrativa"]
    XAI --> TREE["SHAP da árvore base"]
    MODEL -. "estimador base" .-> TREE
    DATA["Bronze / Silver / Gold"] --> TRAIN["Treinamento e validação offline"]
    TRAIN -. "artefato confiável" .-> MODEL
```

O treinamento é **offline**. O dashboard não treina nem carrega modelos diretamente: consulta a API local.

## Stack

| Camada | Tecnologias |
|---|---|
| Linguagem e ambiente | Python 3.11, uv |
| Dados | Pandas, NumPy, PyArrow |
| Machine Learning | Scikit-learn, imbalanced-learn |
| Calibração | CalibratedClassifierCV / Isotonic Regression |
| Explicabilidade | SHAP |
| Backend | FastAPI, Uvicorn, Pydantic |
| Frontend | Streamlit |
| Integração HTTP | HTTPX |
| Testes | Pytest |
| Artefatos | Joblib |

## Estrutura relevante

```text
ai-financial-risk-intelligence/
├── pyproject.toml
├── uv.lock
├── projects/
│   ├── credit-risk/
│   │   ├── data/
│   │   ├── config/
│   │   │   └── credit_policy_demo.json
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
│   │   └── artifacts/
│   │       └── t05/t05_calibrated_pipeline.joblib
│   └── fraud-detection/       # evolução planejada
└── docs/
```

O `uv.lock` e o artefato Joblib são gerados localmente; sua presença depende da preparação do ambiente e da execução do pipeline.

## Pré-requisitos

- Python **3.11**.
- **uv** instalado.
- Modelo calibrado T05 gerado localmente em `projects/credit-risk/artifacts/t05/t05_calibrated_pipeline.joblib`.
- Porta **8000** disponível para FastAPI e uma porta local para Streamlit (normalmente 8501).

## Instalação

Na raiz do repositório:

```powershell
uv python install 3.11
uv sync --locked --all-packages --group dev
```

> Caso ainda não exista `uv.lock`, execute `uv lock` antes de `uv sync`. Versione o lockfile após resolver as dependências.

Se estiver usando um checkout sem as dependências da interface e da explicabilidade declaradas no projeto Credit Risk:

```powershell
cd projects/credit-risk
uv add fastapi uvicorn httpx shap streamlit
```

## Execução local

Abra **dois terminais** na pasta `projects/credit-risk`.

**Terminal 1: API completa**

```powershell
uv run uvicorn src.credit_explain_api:app --host 127.0.0.1 --port 8000
```

- Documentação interativa: **http://127.0.0.1:8000/docs**
- OpenAPI: **http://127.0.0.1:8000/openapi.json**

**Terminal 2: Dashboard**

```powershell
uv run streamlit run dashboard/app.py
```

Abra o endereço local exibido pelo Streamlit, normalmente **http://localhost:8501**. Clique em **Verificar conexão**, preencha o formulário com dados de demonstração e selecione **Analisar solicitação**.

> Se sua versão local do `dashboard/app.py` ainda usar `from dashboard.api_client import ...` e apresentar `ModuleNotFoundError`, altere o import para `from api_client import CreditAPIClient, DashboardAPIError` ao executar o script com `streamlit run dashboard/app.py`.

## Endpoints

| Método | Endpoint | Objetivo |
|---|---|---|
| GET | `/health` | Estado da API |
| GET | `/model/info` | Identificador e status do modelo |
| POST | `/credit/score` | Probabilidade calibrada e classificação técnica |
| POST | `/credit/decision` | Recomendação e códigos das regras acionadas |
| POST | `/credit/explain?top_n=5` | Contribuições SHAP da árvore base |

**Exemplo de entrada para os três endpoints POST:**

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

Os resultados dependem do artefato treinado. Não há valores de score fixos no código de demonstração.

## Avaliação do modelo

A configuração candidata selecionada na T04 foi **Decision Tree + Class Weight**, com validação cruzada estratificada de cinco folds e seleção por PR-AUC. Na T05, a calibração isotônica foi selecionada por Brier Score de validação.

**Resultados registrados nos experimentos locais:**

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

**Interpretação:** são resultados experimentais apresentados durante o desenvolvimento, não benchmarks independentes nem garantias de desempenho futuro. O mesmo dataset foi utilizado em etapas anteriores; falta validação externa/temporal inédita.

## Explicabilidade e políticas

O endpoint `/credit/explain` retorna duas probabilidades distintas:

- `calibrated_probability_default`: probabilidade do pipeline T05.
- `uncalibrated_tree_probability`: saída da árvore antes da calibração.

As contribuições SHAP são **aditivas no espaço da árvore original**, não no espaço da probabilidade calibrada. Elas não demonstram causalidade nem substituem justificativas legais ou regulatórias.

A política JSON fornecida é **fictícia** e utiliza limiares demonstrativos:

| Probabilidade estimada | Recomendação demonstrativa |
|---|---|
| Até 10% | Aprovação recomendada |
| Acima de 10% até 35% | Revisão manual |
| Acima de 35% | Recusa recomendada |

Há ainda regras de revisão relacionadas à relação valor/renda e ao histórico de inadimplência. **A decisão final permanece humana.**

## Testes e validação

Na pasta `projects/credit-risk`:

```powershell
uv run python -m pytest -q tests/
```

**Última execução informada:** 45 testes aprovados, com um aviso de depreciação de dependência do `TestClient`. O usuário também confirmou o funcionamento local do dashboard e do fluxo integrado de scoring, decisão e SHAP.

Os testes cobrem contratos, pré-processamento, isolamento treino/teste, persistência, scoring, API, políticas, explicabilidade e cliente HTTP. A aprovação da suíte não equivale a homologação para produção.

## Segurança, limitações e próximos passos

**Restrições atuais:**

- Executar apenas em **localhost**. Não expor os endpoints publicamente.
- Não utilizar dados financeiros pessoais reais no MVP.
- Não há autenticação, autorização, auditoria persistente, gestão de decisões humanas nem rate limiting.
- Confirmar a disponibilidade de `loan_grade` e `loan_int_rate` no momento real da concessão.
- Revisar adequação das variáveis, equidade, privacidade, calibração em novos dados e deriva do modelo.
- Nunca carregar arquivos `.joblib` de fontes não confiáveis.

**Evolução planejada:**

1. Auditoria persistente e rastreabilidade das decisões.
2. Testes de integração ponta a ponta e monitoramento.
3. Credit Risk Analyst Agent, consultando scores, políticas e explicações por ferramentas autorizadas.
4. Módulo Fraud Intelligence, reutilizando a infraestrutura compartilhada.
5. Empacotamento Docker e implantação segura após revisão de requisitos.

## Contexto do projeto

Desenvolvido como evolução de estudos de **Credit Risk** para demonstrar práticas de engenharia de dados, Machine Learning, calibração, APIs, explicabilidade e arquitetura modular.

**Status:** MVP 1 funcional e validado localmente; **não homologado para uso bancário real**.
