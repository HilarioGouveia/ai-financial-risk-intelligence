# T12.2-A | Tema, sidebar e cards executivos

Esta entrega **substitui apenas** `dashboard/t121_app.py` e adiciona `dashboard/components/` e um teste. Faça backup do arquivo T12.1 anterior antes de extrair.

## Instalação
Extraia na pasta `projects/credit-risk/`, preservando as pastas.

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
uv run python -m pytest -q tests/test_t122a_visual.py
uv run python -m pytest -q tests/
```

## Mudanças
- Design tokens centralizados em `dashboard/components/theme.py`.
- Sidebar nativa `st.navigation` com Material Symbols, destaque azul para a página ativa e identidade visual.
- Quatro cards executivos com cores semânticas e rótulos distintos para classificação do modelo e recomendação de política.
- Não altera a lógica do agente, API, modelo, SHAP ou auditoria.
- Preserva as seções e rotas da T12.1.

**Limitações:** estilos da sidebar utilizam seletores DOM do Streamlit que podem exigir ajustes em versões futuras. O visual é uma aproximação do mockup. Não há autenticação: execução somente local.
