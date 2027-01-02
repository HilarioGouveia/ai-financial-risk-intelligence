# T13.1-E: integração do comparador de drift

## Implementação

O adaptador foi conectado ao formato real de `src/credit_drift.compare`, cuja resposta mantém `features` como lista. A integração não altera o cálculo PSI nem remove campos do comparador. Ela acrescenta `psi_status` (`estavel`, `atencao`, `alerta`) e `missingness` por feature.

O dashboard `dashboard/drift_monitoring.py` carrega `artifacts/drift/baseline_t05_development_v1_governance_r1.json`, usa os limiares PSI do manifesto e verifica que o hash do CSV de referência enviado corresponde ao `X_dev` da baseline. O CSV atual precisa conter as 11 features do contrato T05.

Categorias atuais desconhecidas continuam incluídas no PSI como categorias próprias. Valores ausentes são omitidos do cálculo PSI/KS original e comparados em separado pelo adaptador. A diferença de ausência que gera alerta é 5 pontos percentuais; esse limite é provisório. Valores numéricos não conversíveis ainda precisam de sinalização explícita de qualidade.

O fluxo integrado compara as 11 features; a distribuição de scores calibrados ainda não foi integrada ao dashboard. O manifesto continua `pending_validation`.

## Testes

```powershell
uv run python -m pytest -q tests/test_t131e_drift_adapter.py
uv run python -m pytest -q tests/
```

Resultado da suíte após integração: **102 aprovados**. O teste visual end-to-end com uma amostra atual real e a aprovação humana permanecem pendentes.
