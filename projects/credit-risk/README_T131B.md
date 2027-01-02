# T13.1-B: scores calibrados do T05 real

Este pacote **não contém** `X_dev`, o artefato T05 ou o código do pipeline do seu projeto. Ele conecta-se a uma função de inferência existente, que precisa ser identificada no repositório. Não há retreinamento, não há scores sintéticos no gerador e não há promoção automática.

## Instalação
Copie `src/credit_baseline_t05_scores.py` e `tests/test_t131b_scores.py` para o projeto.

## Pré-requisito
Exponha uma função Python real no projeto que receba DataFrame das 11 features e retorne vetor 1D de probabilidades **calibradas** do artefato T05. Essa função deve carregar o artefato original e executar o pré-processamento original, sem `.fit()`.

## Executar (PowerShell, a partir da raiz do projeto)

```powershell
uv run python -m src.credit_baseline_t05_scores `
  --baseline artifacts/drift/baseline_t05_development_v1.json `
  --x-dev "$env:TEMP\credit-risk-baseline-xdev\X_dev.csv" `
  --features-json artifacts/drift/features_t05.json `
  --model-artifact CAMINHO_REAL_DO_ARTEFATO_T05 `
  --predict MODULO_REAL:FUNCAO_REAL
```

## Salvaguardas
- Confere hashes completos do CSV e contrato com manifesto anterior, 25.927 linhas e ordem das 11 features.
- Executa inferência duas vezes; rejeita divergência, NaN, valores fora de [0,1] e contagem incorreta.
- Cria **novo** JSON agregado `baseline_t05_development_v1_scores_r1.json`, sem sobrescrever a baseline anterior e sem gravar scores individuais.
- Mantém `pending_validation`; o hash do arquivo declarado não prova, por si só, que a função carregou esse arquivo. Isso exige verificação do código.
- Se `X_dev.csv` foi removido do TEMP, é necessário reconstruí-lo exatamente e conferir o hash antes de executar.

```powershell
uv run python -m pytest -q tests/test_t131b_scores.py
uv run python -m pytest -q tests/
```

**Atenção:** os scores são in-sample; isso não valida generalização. Não usar conjunto de teste para escolher limiares.
