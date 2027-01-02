# T13.1-G: painel de estado e aprovação humana

## Integração aplicada

O componente somente leitura `dashboard/components/baseline_approval.py` está integrado em `dashboard/drift_monitoring.py`. Ele lê a revisão governada `artifacts/drift/baseline_t05_development_v1_governance_r1.json` e mostra estado, decisão, revisor, limitações e SHA-256 do manifesto.

Não existe registro de decisão `artifacts/drift/approval_t05_development_v1.json` no workspace. O painel não cria esse arquivo nem considera a baseline aprovada; mostra `deferred` e `pending_validation`.

O painel só exibirá aprovação efetiva quando o manifesto estiver em estado validado e houver registros explícitos consistentes no manifesto e no arquivo de decisão. Nenhum campo é alterado pelo Streamlit.

## Executar

```powershell
uv run streamlit run dashboard/drift_monitoring.py
```

## Testes

```powershell
uv run python -m pytest -q tests/test_t131_approval_ui.py
uv run python -m pytest -q tests/
```

Último resultado após integração: **111 testes aprovados**. O painel foi integrado; a validação operacional com amostra atual real e qualquer decisão humana permanecem pendentes.
