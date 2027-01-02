# T12: UX/UI unificada do AI Credit Decisioning Copilot

Esta entrega é um **novo ponto de entrada**, preservando `dashboard/app.py`, `dashboard/monitoring.py` e `dashboard/pages/`.

## Instalação
Extraia em `projects/credit-risk/`, preservando as pastas.

## Executar
No terminal 1:
```powershell
uv run uvicorn src.credit_audit_api:app --host 127.0.0.1 --port 8000
```
No terminal 2:
```powershell
uv run streamlit run dashboard/t12_app.py
```

## Testar
```powershell
uv run python -m pytest -q tests/test_t12_ui.py
uv run python -m pytest -q tests/
```

## Notas
- Menu lateral unificado: Simulação, Relatório, Monitoramento, Auditoria e Sobre.
- Simulação e Relatório compartilham o mesmo formulário e o mesmo relatório na sessão Streamlit, sem gravar os dados brutos.
- Consome `CreditRiskAnalystAgent` v0.2; os três endpoints e a auditoria permanecem inalterados.
- O visual aproxima o mockup, mas não reproduz todos os elementos gráficos pixel a pixel.
- O Streamlit deve permanecer acessível apenas localmente; sem autenticação.
- O banco SQLite é lido pelo mesmo processo local para monitoramento e auditoria.
- Valide o formulário contra o contrato de entrada real da API antes de uso além do ambiente demonstrativo.
