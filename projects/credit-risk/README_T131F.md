# T13.1-F: Prediction Drift dos scores calibrados T05

## Integração

O módulo compara o histograma agregado dos scores de referência com os scores atuais calculados pelo pipeline calibrado T05. Ele reutiliza os bins da baseline, calcula PSI com suavização simétrica `epsilon=1e-6`, classifica conforme os limites do manifesto e persiste apenas contagens agregadas e metadados.

O scoring usa `src.credit_baseline_t05_scores:predict_t05_real`; o artefato local precisa ter o mesmo SHA-256 registrado na baseline. Não há `.fit()` nem persistência de scores por linha.

O dashboard `dashboard/drift_monitoring.py` agora exibe drift das 11 features e Prediction Drift dos scores. Ele carrega a revisão governada, confirma o hash do T05 e verifica o hash do CSV `X_dev` de referência.

## Executar com amostra atual real autorizada

Use uma amostra atual com as 11 features T05. Não use `X_dev` como amostra atual. O módulo não gera dados atuais e não aprova automaticamente a baseline.

```powershell
uv run python -m src.credit_prediction_drift `
  --baseline artifacts/drift/baseline_t05_development_v1_governance_r1.json `
  --current-csv CAMINHO_AMOSTRA_ATUAL.csv `
  --features-json artifacts/drift/features_t05.json `
  --model-artifact artifacts/t05/t05_calibrated_pipeline.joblib `
  --predict src.credit_baseline_t05_scores:predict_t05_real
```

Por padrão, o resultado agregado vai para `artifacts/drift/prediction_drift_summary.json`. Se já existir, informe outro destino com `--output`; evidências anteriores não são sobrescritas.

## Testes

```powershell
uv run python -m pytest -q tests/test_t131f_prediction_drift.py
uv run python -m pytest -q tests/
```

## Pendências para homologação

- Executar com uma amostra atual real autorizada e conferir o resultado no Streamlit.
- Revisar os limites PSI e manter a limitação *in-sample* documentada.
- Registrar aprovação humana explícita. O estado permanece `pending_validation`.
