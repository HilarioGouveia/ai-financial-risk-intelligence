# Dashboard oficial | Consolidação T12.2

Este pacote promove a **T12.2-C já validada localmente** para `dashboard/app.py`, sem copiar modelos ou alterar APIs.

## Instalação
Extraia `consolidate_dashboard.py` e `tests/test_dashboard_consolidation.py` na pasta `projects/credit-risk/`, preservando `tests/`.

O arquivo `dashboard/t122c_app.py` deve estar presente, como entregue na T12.2-C. A promoção é recusada caso não esteja presente ou não contenha os componentes esperados.

## Executar a promoção
No PowerShell, dentro de `projects/credit-risk`:
```powershell
uv run python consolidate_dashboard.py
```
O script salva o antigo `dashboard/app.py` como `dashboard/app_pre_t122c_<UTC>.py.bak` e copia a T12.2-C para `dashboard/app.py`. Se já estiver idêntico, não faz alterações.

## Testar
```powershell
uv run python -m pytest -q tests/test_dashboard_consolidation.py
uv run python -m pytest -q tests/
```

## Executar o ponto de entrada oficial
Terminal 1:
```powershell
uv run uvicorn src.credit_audit_api:app --host 127.0.0.1 --port 8000
```
Terminal 2:
```powershell
uv run streamlit run dashboard/app.py
```

## Git
```powershell
git switch -c chore/consolidate-credit-dashboard
git add dashboard/app.py consolidate_dashboard.py tests/test_dashboard_consolidation.py
git commit -m "refactor(dashboard): promote T12.2-C as official Streamlit entrypoint"
```

Não versione os arquivos `.py.bak` com dados locais. Os arquivos experimentais `t121_app.py`, `t122c_app.py` e `dashboard/pages/` podem permanecer por enquanto; `st.navigation` do app oficial gerencia as páginas nativas. Depois da validação visual, remova versões legadas em commit separado.

**Limitação:** a suíte anterior tinha 76 testes aprovados no ambiente local. Este pacote não executa o modelo real neste ambiente; revalide localmente antes do merge.
