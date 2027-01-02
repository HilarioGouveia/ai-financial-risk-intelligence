# T12.2-C | Formulário e acabamento visual

Esta entrega cria um **novo ponto de entrada** `dashboard/t122c_app.py` e preserva os dashboards anteriores.

## Instalação
Extraia na pasta `projects/credit-risk/` mantendo `dashboard/` e `tests/`.

## Execução
Terminal 1:
```powershell
uv run uvicorn src.credit_audit_api:app --host 127.0.0.1 --port 8000
```
Terminal 2:
```powershell
uv run streamlit run dashboard/t122c_app.py
```

## Testes
```powershell
uv run python -m pytest -q tests/test_t122c_ui.py
uv run python -m pytest -q tests/
```

## Melhorias
- Formulário expandido antes da análise e recolhido depois.
- Botão **Nova análise** para limpar o relatório da sessão.
- `st.navigation` e Material Symbols preservados.
- Cards, SHAP divergente, metadados e relatórios em uma interface única.
- Layout com largura máxima, espaçamento, cabeçalho e rodapé responsivos.
- Nenhuma alteração na lógica de ML, política, API ou auditoria.

**Limites:** teste automatizado verifica estrutura, não equivalência pixel a pixel. Validar visualmente em 1366x768 e 1920x1080. Aplicação local sem autenticação.
