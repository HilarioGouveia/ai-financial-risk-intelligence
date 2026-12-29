# Plano de migração (sem alterações no legado)

| Origem | Destino futuro | Próxima ação |
|---|---|---|
| `projects/credit-risk/src/fase1_eda.py` | `projects/credit-risk/src/data/eda.py` | Separar exploração da execução de produção |
| `fase2_preprocessing.py` e `fase3_feature_engineering.py` | `src/data/` e `src/features/` | Testes de paridade e consistência treino/inferência |
| `fase4_data_split.py` | `src/training/preprocessing.py` | Revisar split, SMOTE e calibração |
| `fase5_modelagem.py` | `src/training/train.py` | Validação cruzada; teste final isolado |
| `fase6_avaliacao.py` | `src/evaluation/` | Corrigir critério de escolha do campeão |
| `fase7_inferencia.py` | `src/inference/service.py` | Extrair função independente do Streamlit |
| `app.py` | `services/dashboard/` | Consumir API, não treinar ao abrir tela |
| Notebook de fraude (não anexado como arquivo) | `projects/fraud-detection/notebooks/` | Adicionar original e extrair módulos |
| Código de scoring | `services/api/` | Criar endpoints `/credit/score` e `/fraud/score` |
| Políticas e modelos de entrada | `shared/contracts/` | Criar schemas e contratos versionados |

## Decisões
- Monorepositório, com domínios separados.
- Não misturar datasets ou alvos de crédito e fraude.
- Agentes consultam serviços; não determinam concessão/bloqueio diretamente.
- Kafka/Redis ficam fora do MVP inicial.
- Testes e validação antes de substituir qualquer módulo legado.
