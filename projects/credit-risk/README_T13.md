# T13 | Model Monitoring & Drift Detection (MVP local)

## Escopo
Compara uma referência e uma amostra atual fornecidas pelo usuário. A integração T13.1 acrescenta uma baseline T05 versionada baseada em `X_dev`, com estatísticas agregadas e scores calibrados. Não gera dados atuais nem lê os dados brutos do SQLite de auditoria.

- PSI com bins fixados pela referência (quantis numéricos) e suavização `epsilon=1e-6`.
- KS de duas amostras para variáveis numéricas.
- PSI categórico para variáveis categóricas.
- Alerta demonstrativo configurável por PSI; dados insuficientes são sinalizados sem alerta.
- Snapshot de **resultados agregados** em SQLite separado; nenhum CSV ou linha de solicitante é gravado.
- Dashboard Streamlit local disponível em `dashboard/drift_monitoring.py`, separado do painel de monitoramento operacional do Copilot.

## Instalar
Extraia na pasta `projects/credit-risk/` preservando `src/`, `dashboard/` e `tests/`.

## Executar testes
```powershell
uv run python -m pytest -q tests/test_t13_drift.py
uv run python -m pytest -q tests/
```

## Executar dashboard
```powershell
uv run streamlit run dashboard/drift_monitoring.py
```

Envie um CSV de referência e outro atual **com as mesmas colunas**. Selecione as variáveis a monitorar e calcule. Para Prediction Drift, inclua a coluna `probability_default` em ambos os CSVs, obtida de um processo de scoring autorizado. O módulo não coleta scores automaticamente.

## Governança e limites
- A baseline T05 atual representa `X_dev`, uma população de desenvolvimento in-sample, e permanece `pending_validation`.
- As estatísticas agregadas e os scores de referência estão versionados em `artifacts/drift/`; nenhum registro individual foi adicionado.
- Ainda falta uma amostra atual real autorizada para executar e revisar Data Drift, missingness e Prediction Drift operacional.
- O painel de aprovação humana é somente leitura. Nenhuma aprovação foi registrada.
- Não há inferência automática, monitoramento contínuo, agendamento ou integração direta com o banco de auditoria existente.
- Os thresholds de PSI são heurísticos, não prova de perda de desempenho. KS pressupõe amostras adequadas e dados contínuos.
- Não mede model drift de desempenho sem rótulos reais de inadimplência; apenas mudança de distribuição de atributos e scores.
- Não utilizar dados pessoais em CSVs sem autorização, minimização, retenção e controles de acesso.
- SQLite não é armazenamento imutável nem serviço de produção; não exponha Streamlit publicamente.
- Bancos SQLite, modelos serializados e outros artefatos locais permanecem ignorados pelo Git.
