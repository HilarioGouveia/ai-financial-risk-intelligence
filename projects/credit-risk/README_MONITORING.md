# Monitoramento básico do Credit Risk

Copie os arquivos para `projects/credit-risk/` preservando `src/`, `dashboard/` e `tests/`.

Execute a partir de `projects/credit-risk`:

```powershell
uv run python -m pytest -q tests/test_credit_monitoring.py
uv run python -m pytest -q tests/
uv run streamlit run dashboard/monitoring.py
```

O monitor utiliza o mesmo `CREDIT_AUDIT_DB` da auditoria (padrão `artifacts/audit/credit_audit.sqlite3`), somente em leitura. Não é necessário iniciar a API para consultar eventos já gravados. Se o banco estiver em outro local, defina `CREDIT_AUDIT_DB` antes de iniciar o Streamlit.

Indicadores: volume por hora UTC, volume por endpoint, erros HTTP >=400, taxa de erros, média, P50 e P95 (interpolação linear). Períodos configuráveis de 1 a 720 horas. Sem dados = N/D para latências. Não registra dados pessoais.

**Limites:** mede requisições registradas, não disponibilidade externa, drift, fairness ou qualidade preditiva. Sem autenticação: apenas execução local. SQLite deve ser protegido e possuir política de retenção/backup.
