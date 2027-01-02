# T13.1-H | Validação Operacional e Encerramento Controlado

## Escopo
Implementa um **gate de evidências** para a revisão humana da baseline T05. Não executa Data Drift ou Prediction Drift por conta própria: esses cálculos permanecem nos módulos e dashboard T13.1-E/F. Não cria dados atuais, não infere autorização e **nunca** altera o manifesto nem aprova automaticamente.

## Instalação
Copie `src/t131h_operational_validation.py`, `tests/test_t131h_operational_validation.py` e `T13_1_H_EVIDENCE_TEMPLATE.json` para o projeto.

## Processo
1. Obter uma amostra atual real autorizada, diferente de `X_dev`, e documentar fonte, autorização, período, hash e tamanho. Não publicar registros pessoais.
2. Executar o comparador real e o dashboard, incluindo Data Drift, missingness e Prediction Drift com T05 calibrado; registrar apenas resultados agregados.
3. Revisar PSI 0,10/0,25 e limite provisório de ausência 5 p.p.; registrar justificativa e inspeção visual.
4. Executar testes completos e registrar hash do log e commit.
5. Preencher uma **cópia** de `T13_1_H_EVIDENCE_TEMPLATE.json` com evidências reais, sem marcar verificações não executadas como `true`.
6. Rodar o gate:

```powershell
uv run python -m src.t131h_operational_validation `
  --baseline artifacts/drift/baseline_t05_development_v1_governance_r1.json `
  --evidence T13_1_H_EVIDENCE_REAL.json
```

O relatório `artifacts/drift/t131h_validation_report.json` terá `deferred` enquanto faltar qualquer evidência. Se todas as verificações forem preenchidas, emitirá apenas `ready_for_human_review`. O aprovador deve seguir `docs/T13.1-G_ Processo de Aprovação Humana.md` e registrar uma decisão explícita separada. Nunca promover a baseline automaticamente.

## Testes
```powershell
uv run python -m pytest -q tests/test_t131h_operational_validation.py
uv run python -m pytest -q tests/
```

## Limitações
- Sem amostra atual real autorizada, não é possível concluir H2 nem a homologação operacional.
- O gate verifica presença e consistência básica de evidências declaradas; não comprova autenticidade ou correção dos cálculos. Isso exige revisão técnica e humana.
- A versão upstream do Bronze continua não identificada, salvo evidência nova.
- O dashboard Streamlit existe e está integrado, mas a validação operacional com uma amostra atual real ainda não foi executada.

## Execução local atual
- O exemplo baixado foi tratado apenas como ilustrativo; não foi usado como evidência.
- `T13_1_H_EVIDENCE_PENDING.json` registra o contrato validado e mantém como não executadas as etapas dependentes de amostra atual.
- O gate gerou `artifacts/drift/t131h_validation_report.json` com decisão `deferred`, 13 verificações pendentes e `human_approval=false`.
- A suíte completa passou com **115 testes**. O hash do log está no registro de evidência; o commit não foi preenchido porque as alterações ainda não foram commitadas.
