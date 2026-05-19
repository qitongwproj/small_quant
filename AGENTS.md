# small_quant Agent Instructions

This repository builds and backtests quantitative research strategies. Protect the local machine and the user's existing Python environment.

## Scope

- Work only inside `/home/qitong/repo/small_quant` unless the user explicitly asks otherwise.
- Do not modify files in `/home/qitong`, sibling repositories, global shell configuration, Conda environments, or system package locations.
- Do not run destructive Git commands such as `git reset --hard`, `git checkout --`, or broad cleanup commands.

## Environment Safety

- Do not install packages globally.
- Do not change the user's `base` Conda environment.
- Prefer the already available Python 3.11 stack: `pandas`, `matplotlib`, `pytest`, and `pyyaml`.
- If a new dependency is truly required, ask first and prefer a project-local virtual environment.

## Data Safety

- Raw market data cache under `data/raw/` is considered user data.
- Do not silently overwrite cached data. Use explicit refresh flags or write a new dated file.
- Keep generated reports under `reports/` and JSON signals under `signals/`.
- Do not treat generated research output as investment advice.

## Commands

Recommended commands from this repository root:

```bash
PYTHONPATH=src python -m small_quant.cli run-backtest --config config.yaml
PYTHONPATH=src python -m pytest
```

