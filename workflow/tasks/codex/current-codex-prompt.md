# Codex Prompt — TASK-014

## Task

TASK-014: Cable ResearchBacktester into CLI as the canonical backtest tool

## Context

Project root: C:\Users\paolo\WORKSPACCIO\PROJECTS\trading-bot

You are implementing TASK-014 for the trading-bot project. The goal is to wire
`ResearchBacktester` (cost-aware, already exposes `net_annualized_sharpe_ratio`) into
the three CLI entry points that currently use the naive `Backtester` (no fees, no slippage).

Current state:
- `bot/core/research_backtester.py` exists and is fully implemented (TASK-008 done).
  It exposes `net_annualized_sharpe_ratio` as a key in its result dict.
- `bot/core/backtester.py` exists (naive engine -- preserve unchanged).
- `scripts/backtest.py` uses the naive `Backtester` -- needs `--engine` flag.
- `scripts/backtest_run.py` uses the naive `Backtester` -- needs `--engine` flag.
- `scripts/optimize_ma.py` uses the naive `Backtester` for grid search ranking -- needs
  to rank by `net_annualized_sharpe_ratio` via `ResearchBacktester`.
- pytest baseline: 99 tests passing.
- ruff: 0 errors. mypy: 0 errors.

## Implementation Instructions

### Step 1 -- Read before writing

Before touching any file, read:
1. `bot/core/research_backtester.py` -- understand its `run()` signature and return dict keys.
2. `bot/core/backtester.py` -- understand its `run()` signature for backward compat.
3. `scripts/backtest.py` -- current implementation.
4. `scripts/backtest_run.py` -- current implementation.
5. `scripts/optimize_ma.py` -- current implementation.

### Step 2 -- scripts/backtest.py

Add an `--engine` argument (choices: `research`, `simple`; default: `research`).
When `--engine research`:
  - Instantiate and call `ResearchBacktester` instead of `Backtester`.
  - Print all cost-aware metrics: `gross_return_pct`, `net_return_pct`, `total_fees_paid`,
    `total_slippage_cost`, `turnover_ratio`, `max_drawdown_pct`, `annualized_volatility_pct`,
    `net_annualized_sharpe_ratio`.
When `--engine simple`:
  - Preserve existing behavior exactly.

### Step 3 -- scripts/backtest_run.py

Same `--engine` flag with the same logic as Step 2.

### Step 4 -- scripts/optimize_ma.py

Add `--engine` flag (choices: `research`, `simple`; default: `research`).
When `--engine research` (default):
  - Use `ResearchBacktester` for each grid point.
  - Rank by `net_annualized_sharpe_ratio` (print this column in the ranking table).
When `--engine simple`:
  - Preserve existing behavior exactly (rank by existing Sharpe metric).

### Step 5 -- Tests

Add to the `tests/` directory:
1. A test (`tests/test_cli_engine_routing.py` or similar) that:
   - Asserts `scripts/backtest.py --engine research` produces output / result dict containing
     all cost-aware metric keys listed above (mock or stub exchange/data calls as needed).
   - Asserts `scripts/optimize_ma.py` with default engine routes through `ResearchBacktester`
     (use `unittest.mock.patch` to inspect calls).
2. Do not break existing tests.

### Step 6 -- Quality gates

After all changes, run in this exact order:
1. `python scripts/validate.py` -- must exit 0.
2. `pytest` -- must pass all tests including new ones.
3. `ruff check .` -- must report 0 errors.
4. `mypy bot/` -- must report 0 errors.

## Hard constraints

- Do NOT modify: `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`, `ruff.toml`.
- Do NOT change `ResearchBacktester`'s public interface or output keys.
- Do NOT remove or rename `bot/core/backtester.py`.
- Do NOT change default risk parameters or fee/slippage defaults.
- Do NOT commit. Do NOT push.

## Required output

Report:
- Every file changed or created (with a one-line description of what changed).
- Every command executed and its result.
- Before/after error counts for ruff and mypy.
- Final pytest count (e.g., "102/102 PASSED").
