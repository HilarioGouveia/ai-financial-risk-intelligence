# Credit Risk Analyst Agent v0.2

Substitua `projects/credit-risk/src/credit_analyst_agent.py` pelo arquivo deste pacote e acrescente `tests/test_credit_analyst_agent_v02.py`. Faça backup do módulo anterior.

## Mudanças
- Exige `human_review_required is True` **explicitamente** no JSON de `/credit/decision`; ausente, falso ou valor não booleano gera `AgentContractError`.
- Mantém `aumenta_risco` e `reduz_risco` como rótulos SHAP, preservando o valor numérico.
- Inclui `shap_metadata` com campos existentes de espaço, valor-base, probabilidade da árvore e nota explicativa.
- Continua validando igualdade de probabilidades e versão do modelo nos três serviços.
- Nenhum LLM, decisão autônoma, endpoint novo ou alteração do modelo.

## Validação
```powershell
cd D:\Projects\ai-financial-risk-intelligence\projects\credit-risk
uv run python -m pytest -q tests/test_credit_analyst_agent_v02.py
uv run python -m pytest -q tests/
```

## Integração
Com a API local ativa, use `CreditRiskAnalystAgent().analyze(applicant)` com o mesmo dicionário enviado ao scoring.

**Atenção:** os nomes dos campos de metadados SHAP variam entre contratos. Esta versão reconhece `shap_output_space`, `shap_space`, `shap_base_value`, `uncalibrated_tree_probability`, `explanation_note`, `shap_note`, `note` e `limitations`. Campos ausentes não são inventados. Valide com o JSON real antes de concluir a integração.
