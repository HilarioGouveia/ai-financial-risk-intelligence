# T13.1-D: Correções de governança

Este pacote adiciona funções para aplicar os limiares PSI do manifesto, comparar taxas de ausência e criar **nova revisão** do manifesto com proveniência e aprovação humana ainda pendente. **Não altera automaticamente o comparador `src/credit_drift.py`**, cujo código não foi disponibilizado. Para corrigir essa lacuna em execução, substitua o cálculo de status do comparador pela chamada `psi_status(psi, manifest)` e passe as contagens de nulos a `missing_comparison` para cada feature, incluindo valores ausentes na amostra atual. Os limites de ausência (default 5 pontos percentuais) são propostos e exigem revisão.

## Instalação
Copie os arquivos `src/credit_baseline_governance.py` e `tests/test_t131d_governance.py` para o projeto.

## Gerar revisão (PowerShell)
```powershell
uv run python -m src.credit_baseline_governance `
  --baseline artifacts/drift/baseline_t05_development_v1_scores_r1.json `
  --bronze-sha256 HASH_COMPLETO_DE_64_CARACTERES `
  --dataset-id ID_REAL_DO_BRONZE `
  --dataset-version VERSAO_REAL `
  --cleaning-procedure REFERENCIA_REAL_DA_LIMPEZA `
  --split-procedure REFERENCIA_REAL_DA_DIVISAO `
  --pipeline-id IDENTIFICADOR_REAL_DO_T05 `
  --evidence T13_1_FORMAL_VALIDATION.md
```

O comando recusa campos vazios e hashes abreviados. Não substitui os JSON anteriores, não cria scores individuais, e não muda `pending_validation`.

## Testes
```powershell
uv run python -m pytest -q tests/test_t131d_governance.py
uv run python -m pytest -q tests/
```

## Ainda exigido para aprovação
- Verificar os metadados de proveniência preenchidos com valores reais, e registrar o Bronze SHA completo.
- Integrar os helpers ao comparador real e adicionar testes de integração para missingness e atenção 0,10.
- Revisar os limiares PSI e ausência, e obter aprovação humana explícita em processo controlado posterior.
