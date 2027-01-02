# Integração Streamlit + Credit Risk Analyst Agent v0.2

Este pacote adiciona uma **página Streamlit**, sem substituir `dashboard/app.py`.

## Instalação
Extraia o pacote na pasta `projects/credit-risk`, preservando as pastas. Streamlit reconhece `dashboard/pages/` ao executar o app principal.

## Execução
Terminal 1:
```powershell
uv run uvicorn src.credit_audit_api:app --host 127.0.0.1 --port 8000
```
Terminal 2:
```powershell
uv run streamlit run dashboard/app.py
```
Abra **Relatorio do Analista** na navegação de páginas do Streamlit. O monitoramento independente permanece em `dashboard/monitoring.py`.

## Testes
```powershell
uv run python -m pytest -q tests/test_analyst_page_contract.py
uv run python -m pytest -q tests/
```

## Cuidados
- Reutiliza `CreditRiskAnalystAgent` v0.2 e seus contratos; o modelo e políticas não são duplicados.
- O relatório é mantido na sessão Streamlit e pode ser baixado manualmente. Não é persistido em SQLite.
- A API de auditoria registra as chamadas a score, decision e explain, não o relatório composto.
- Sem autenticação, usar apenas localmente. O JSON baixado deve ser tratado como informação sensível.
- Verifique se a lista de campos do formulário coincide com o contrato real da API. A versão atual inclui `loan_percent_income` derivado de valor/renda anual.
