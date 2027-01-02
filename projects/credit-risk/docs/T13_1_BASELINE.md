# T13.1: Development baseline T05

## Escopo e limitações
- Mantém T05 intacto, não retreina, não altera `dashboard/app.py`.
- Usa **somente** CSV `X_dev` fornecido pelo responsável e lista exata de 11 features extraída do contrato T05.
- Se os scores calibrados do T05 real já estiverem no CSV, informe a coluna e a proveniência. Este pacote **não infere** scores do modelo nem certifica a origem da coluna.
- Scores sobre `X_dev` são **in-sample**, não independentes do ajuste.
- Manifesto é **sempre** `pending_validation`, inclusive com scores presentes. A aprovação requer revisão humana da origem, partição, scores reais e limiares.
- Apenas estatísticas agregadas são gravadas no JSON; hashes referem-se aos arquivos originais. O CSV não é copiado.

## Instalação
Copie `src/credit_baseline.py` e `tests/test_t131_baseline.py` para as pastas homônimas do projeto. Requer pandas, numpy e pytest.

Crie `features_t05.json` contendo a lista **real** das 11 features (não nomes inventados). Exemplo de execução:

```powershell
uv run python -m src.credit_baseline --x-dev caminho/para/X_dev.csv --features-json caminho/para/features_t05.json
```

Para incluir scores já calculados pelo **T05 real** no mesmo CSV:

```powershell
uv run python -m src.credit_baseline --x-dev caminho/para/X_dev_com_scores.csv --features-json caminho/para/features_t05.json --score-column probability_default --score-provenance "artefato T05 e script de inferencia identificados"
```

O CSV com scores deve ter a mesma população X_dev, mesma ordem/identificação de linhas e transformação compatível com o contrato. Verifique isso externamente antes de aprovar.

```powershell
uv run python -m pytest -q tests/test_t131_baseline.py
uv run python -m pytest -q tests/
```

## Critérios para mudar status em processo controlado posterior
1. Dataset de origem, versão, licença e partição X_dev documentados.
2. Hash SHA-256 e número de registros conferidos.
3. 11 features e tipos verificados contra contrato real do T05.
4. Scores reproduzidos com artefato calibrado T05 e pipeline real, alinhamento de linhas confirmado.
5. Limiares 0.10/0.25 configurados e revisados na implementação T13; testes e inspeção aprovados.
6. Revisor humano registra evidências e versão; nunca promover automaticamente.

**Nota:** sem arquivos locais do modelo e de X_dev, nenhuma baseline real é distribuída neste pacote.
