# T02: Ambiente reproduzivel com uv

## Configuracao
- Python 3.11 (arquivo `.python-version` na raiz).
- Workspace com dois membros: `projects/credit-risk` e `projects/fraud-detection`.
- Cada membro mantem dependencias proprias em seu `pyproject.toml`.
- Um unico `uv.lock` na raiz sera gerado pelo `uv lock`.

## Preparacao (na raiz do repositorio)
```bash
uv python install 3.11
uv lock
uv sync --all-packages --group dev
uv run python scripts/check_environment.py
uv run python -m compileall -q projects/credit-risk/src
```

## Execucao do credito
O codigo original usa imports `from src...`; por isso execute a partir da pasta do projeto:
```bash
cd projects/credit-risk
uv run python -m src.run_pipeline
uv run streamlit run src/app.py
```

## Reproducao posterior
Depois de gerar e versionar o `uv.lock` na raiz:
```bash
uv sync --locked --all-packages --group dev
```

## Observacoes
- `uv.lock` **nao acompanha este pacote**: o registro PyPI retornou HTTP 403 neste ambiente, impedindo a resolucao real. Nao crie lockfile manualmente.
- Os limites de versao no Fraud Detection sao uma configuracao inicial, ainda nao validada contra o notebook original.
- O ambiente foi configurado, mas a instalacao das dependencias e a execucao dos pipelines nao foram validadas.
- Se o comando `uv sync --group dev` nao reconhecer o grupo, execute `uv sync --all-packages` e use as ferramentas de desenvolvimento pelo ambiente do projeto de credito.
