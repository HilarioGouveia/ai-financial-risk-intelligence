# T12.1 | Navegação nativa e Design System

## Instalação
Extraia na pasta `projects/credit-risk/`, preservando a estrutura. Este pacote adiciona `dashboard/t121_app.py` e `tests/test_t121_navigation.py`; não substitui os dashboards anteriores.

## Execução
Terminal 1:
```powershell
uv run uvicorn src.credit_audit_api:app --host 127.0.0.1 --port 8000
```
Terminal 2:
```powershell
uv run streamlit run dashboard/t121_app.py
```

## Testes
```powershell
uv run python -m pytest -q tests/test_t121_navigation.py
uv run python -m pytest -q tests/
```

## Mudanças
- `st.navigation` + cinco `st.Page` com URLs distintas.
- Ícones `:material/...:` nativos.
- Layout unificado com cabeçalho, cards e painéis consistentes.
- Estado do relatório compartilhado entre simulação e relatório.
- Integração existente com agente v0.2, auditoria e monitoramento preservada.

**Limites:** visual aproximado ao mockup, não pixel a pixel; execução local sem autenticação; não utilizar para concessão real de crédito. `st.navigation` ignora o diretório legado `pages/` enquanto este ponto de entrada estiver ativo.
