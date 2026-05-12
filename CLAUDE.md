# Project Claude Bootstrap

## PROJECT_LOAD_ORDER

Read these files first:

@feature.md
@workflow/memory/INDEX.md
@workflow/memory/PROJECT-STATE.md
@workflow/memory/ACTIVE-TASKS.md
@workflow/memory/DECISIONS.md

## PROJECT_AUTHORITY

This repository is the source of truth for this project.

Authority order:

1. Current user instruction.
2. This project repository.
3. feature.md.
4. workflow/memory/PROJECT-STATE.md.
5. workflow/memory/ACTIVE-TASKS.md.
6. workflow/memory/DECISIONS.md.
7. Global CLAUDE-OPS memory.

## HARD_RULES

- Do not scan the full repository unless explicitly required.
- Use workflow/memory/INDEX.md as the retrieval router.
- Keep project memory compact.
- Update memory only when project state changes.
- Do not duplicate information across files.
- Do not treat session logs as source of truth.
- Commit only at meaningful milestones unless the user instructs otherwise.

## SESSION_START_CONTRACT

At the start of project work, Claude must identify:

- current objective
- loaded files
- active task
- blockers
- next action

## SESSION_CLOSE_CONTRACT

Before ending substantial work, Claude must propose updates to:

- workflow/memory/PROJECT-STATE.md
- workflow/memory/ACTIVE-TASKS.md
- workflow/memory/DECISIONS.md
- workflow/memory/SESSION-LOG.md

## STACK

Python 3.12, ccxt (Binance), pandas, pydantic v2, aiosqlite, PyYAML, pytest + pytest-asyncio, ruff, mypy. Optional: ollama (LLM strategy), Telegram notifications.

## COMMANDS

```bash
pip install -r requirements.txt -r requirements-dev.txt  # install all dependencies
python -m pytest                                          # run tests (asyncio strict mode)
ruff check .                                              # lint
mypy .                                                    # type check
python scripts/backtest.py --help                         # standard backtest (CSV input)
python scripts/backtest_run.py --help                     # live-data backtest (Binance OHLCV)
python scripts/optimize_ma.py --help                      # MA parameter grid search
python -m bot                                             # run trading loop (paper mode default)
```

## GOTCHAS

- First run requires a .env file with credentials. config.yaml holds the structure (empty string placeholders); copy its credential keys into .env.
- Live trading requires explicit `mode: live` in config.yaml AND real Binance API keys in .env. Also requires passing all 5 readiness gates (D011): backtest, paper trading, risk, operations, manual approval.
- Paper trading fetches real OHLCV from Binance public API — requires network access.
- Two incompatible backtester classes: Backtester (no cost modeling) and ResearchBacktester (cost-aware, requires StrategyConfig domain object). Results are not comparable. ResearchBacktester is the canonical instrument for performance measurement (D011).
- LLM strategy (F007) is experimental and non-deterministic. Do not use in live trading.
- All async tests require pytest-asyncio with asyncio_mode = strict (set in pytest.ini — do not override).
