# T13.1-B | Evidências de validação formal

## Resultado

As verificações locais de integridade, frequência e reprodutibilidade passaram. A baseline continua **`pending_validation`**: ainda falta aprovação humana explícita e o fluxo end-to-end com uma amostra atual real.

## 1. Integridade dos artefatos

| Artefato | SHA-256 | Resultado |
| --- | --- | --- |
| Bronze `data/bronze/credit_risk_dataset.csv` | `ce3c6d2167717bf1627d1c0c81cbccd28323cd4aa7b96d542599366d5ff6aac8` | Conferido localmente |
| `X_dev.csv` | `eaa3008dc06b1193eaff1c56dffbcf71119401c21760bb48f953d374f93d881b` | Igual ao manifesto |
| T05 `t05_calibrated_pipeline.joblib` | `a2e61bf852e98b4ae20147cf9e129ab3f3ebfd02a92abdacec934a8b84b3f165` | Igual ao manifesto |
| Contrato `features_t05.json` | `1086ca4a90edb1dd103fe3c2b56c6eb83b8e9ed6338fb86e153fb1efddf27a1b` | Igual ao manifesto |

O Bronze tem 32.581 linhas. Após a limpeza determinística do T05 restam 32.409; a divisão estratificada com `test_size=0.20` e `random_state=42` produz `X_dev` com 25.927 linhas. O teste final, já utilizado na T04, não foi usado para criar a referência.

## 2. Consistência das distribuições

- As 11 features estão na ordem do contrato T05.
- Em cada feature, as frequências e os ausentes totalizam 25.927. Os histogramas de features e probabilidades também somam 25.927.
- Não foram encontrados valores não finitos, categorias fora do domínio T05 nem probabilidades fora de `[0, 1]`.
- A população tem 721 ausentes em `person_emp_length` e 2.469 em `loan_int_rate`; os ausentes estão contabilizados na baseline.
- Há 6 valores iguais a zero em `loan_percent_income` no `X_dev` de origem. Eles são finitos e foram preservados; são compatíveis com arredondamento a duas casas, pois a razão calculada de `loan_amnt / person_income` nesses casos fica entre `0.00128` e `0.00485`. O contrato online deriva essa razão sem arredondamento.
- As probabilidades ficaram entre `0.013114754098360656` e `0.99725123694337547`. Frequências por faixa `[0, 0.1, ..., 1]`: `[14636, 5874, 1164, 259, 32, 35, 0, 198, 44, 3685]`.

## 3. Reprodutibilidade

- Versão declarada: `credit-risk-t05-isotonic-candidate`.
- O scoring carregou `artifacts/t05/t05_calibrated_pipeline.joblib`, um `CalibratedClassifierCV` com um estimador calibrado. A chamada usa o pipeline serializado e não executa `fit()`.
- A ordem das 11 colunas foi validada antes do scoring.
- Cada geração comparou duas inferências no mesmo processo e exigiu igualdade exata. Uma verificação independente em dois processos também produziu o mesmo SHA-256 do vetor de scores: `63fcc7ae2e962f71e32a272c2bda9ed604c4dd4b1579c146d2bda3a50867638e`.
- Os dois processos produziram o mesmo histograma agregado. Scores individuais não foram persistidos.

## 4. Configuração de drift

- A baseline declara PSI de atenção `0.10` e alerta `0.25`.
- O cálculo PSI original continua inalterado. O dashboard usa o limiar de alerta `0.25` do manifesto e o adaptador aplica `0.10`/`0.25` para exibir `estavel`/`atencao`/`alerta`.
- Categorias atuais desconhecidas são incluídas na união das categorias da referência e da amostra atual. Um teste local contou a categoria nova e gerou PSI `4.330517`.
- Nulos numéricos e categóricos são descartados antes do PSI/KS, mas o adaptador agora compara as taxas de ausência da referência e da amostra atual, com alerta provisório de 5 pp. Valores numéricos não conversíveis ainda podem ser convertidos em ausentes pelo cálculo PSI sem sinalização equivalente de qualidade.

## 5. Governança

O manifesto identifica `X_dev` como `development_population`, registra `independent_from_training=false` e `scores_in_sample=true`. Os scores foram executados com o artefato T05 real. A baseline não demonstra independência nem desempenho fora da amostra.

O manifesto permanece `pending_validation`. A nova revisão `baseline_t05_development_v1_governance_r1.json` registra o caminho do Bronze, sua versão local identificada pelo SHA-256, o procedimento de limpeza, o split T05, a identidade declarada do pipeline e o hash Bronze completo. A versão upstream/publicação do dataset não está disponível no repositório. O painel somente leitura está integrado e exibe `deferred`; nenhum arquivo de decisão humana existe.

Os helpers de T13.1-D foram conectados ao resultado real em lista de `src/credit_drift.py`, sem alterar o cálculo PSI nem sua estrutura original. `dashboard/drift_monitoring.py` carrega o manifesto governado e recusa o CSV de referência quando seu hash não corresponde ao `X_dev` registrado. A T13.1-F também foi integrada: o dashboard verifica o hash do artefato T05 e calcula Prediction Drift com o preditor calibrado real, persistindo apenas contagens agregadas. O fluxo não foi executado com dados atuais porque não há uma amostra atual autorizada no workspace.

## Estado dos critérios

| Aspecto | Estado |
| --- | --- |
| Integridade dos quatro artefatos | Validada localmente; hash Bronze ainda não está no manifesto da baseline |
| Distribuições e probabilidades | Validada, com observação dos seis zeros em `loan_percent_income` |
| Reprodutibilidade | Validada em duas execuções independentes |
| PSI, missingness e Prediction Drift | Integrados no dashboard; parsing numérico inválido requer sinalização e o limite de missingness 5 pp é provisório |
| Proveniência local | Registrada na revisão `governance-r1`; origem upstream ainda desconhecida |
| Execução com amostra atual real | Pendente; não há arquivo atual autorizado no workspace |
| Painel de governança | Integrado em modo somente leitura; decisão `deferred` |
| Governança e aprovação humana | Pendente; aprovação explícita ausente |

Suíte completa após as integrações T13.1-E/F/G: **111 testes aprovados**. A compilação dos módulos do dashboard e Prediction Drift também passou.

## T13.1-H | Gate de encerramento

O gate foi executado usando `T13_1_H_EVIDENCE_PENDING.json`, não o JSON ilustrativo baixado. O resultado está em `artifacts/drift/t131h_validation_report.json`: decisão `deferred`, 13 verificações pendentes e `human_approval=false`. O registro contém o hash do log da suíte completa de **115 testes aprovados**; `git_commit` permanece nulo porque estas alterações não foram commitadas. Sem uma amostra atual real autorizada, não foram executados Data Drift, missingness nem Prediction Drift operacional.
