# Auditoria persistente (MVP local)

## Instalação
Copie `src/credit_audit.py`, `src/credit_audit_api.py` e `tests/test_credit_audit.py` para `projects/credit-risk/` preservando as pastas.

Adicione ao `.gitignore`:
```
*.sqlite3
*.sqlite3-wal
*.sqlite3-shm
```

## Execução
A partir de `projects/credit-risk`:
```
uv run python -m pytest -q tests/test_credit_audit.py
uv run python -m pytest -q tests/
uv run uvicorn src.credit_audit_api:app --host 127.0.0.1 --port 8000
```

Para escolher o banco (PowerShell):
```
$env:CREDIT_AUDIT_DB = 'artifacts/audit/credit_audit.sqlite3'
```

## Comportamento
- Registra somente requisições POST em `/credit/score`, `/credit/decision`, `/credit/explain`.
- Registra ID gerado pelo servidor, timestamp UTC, endpoint, status HTTP, duração e sucesso/erro.
- Não armazena dados do solicitante, corpo de requisição/resposta, scores, SHAP ou identificadores pessoais.
- Em falha de gravação, retorna 503 em vez do resultado; isso não garante atomicidade com efeitos externos.
- `AuditStore.list_recent(limit)` é uma função Python interna, **não** endpoint HTTP público.
- Banco local deve ter controle de acesso, backup, retenção e criptografia do volume se necessário.
- SQLite não é trilha imutável nem solução regulatória homologada; para produção, usar armazenamento protegido contra alteração, autenticação, controle de acesso e políticas de retenção.
