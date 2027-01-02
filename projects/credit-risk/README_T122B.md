# T12.2-B | Gráfico SHAP divergente e metadados

Substitua `dashboard/t121_app.py` pela versão deste pacote e copie `dashboard/components/shap_chart.py`, `dashboard/components/report_metadata.py` e `tests/test_t122b_shap.py` para `projects/credit-risk/`. Os módulos `theme.py` e `metric_cards.py` da T12.2-A devem continuar instalados.

## Executar
```powershell
uv run uvicorn src.credit_audit_api:app --host 127.0.0.1 --port 8000
```
Em outro terminal:
```powershell
uv run streamlit run dashboard/t121_app.py
```

## Testes
```powershell
uv run python -m pytest -q tests/test_t122b_shap.py
uv run python -m pytest -q tests/
```

## O que muda
- Gráfico Altair divergente, eixo central zero, azul para SHAP negativo e vermelho para positivo, ordenado por magnitude absoluta.
- Metadados apresentados como indicadores: espaço SHAP, base, probabilidade da árvore e probabilidade calibrada.
- Nota metodológica e limitações preservadas.
- Nenhuma alteração no modelo T05, política, API ou agente v0.2.

## Limites
- Os valores SHAP explicam a saída **não calibrada** da árvore, não diretamente a probabilidade isotônica.
- Valores e direções inconsistentes geram erro, em vez de um gráfico enganoso.
- Layout visual ainda requer inspeção no Streamlit local.
