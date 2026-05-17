# Codex Prompt — TASK-015

## Task

TASK-015: Add walk-forward optimization

## Context

Project root: C:\Users\paolo\WORKSPACCIO\PROJECTS\trading-bot

You are implementing TASK-015 for the trading-bot project. The goal is to add a walk-forward
optimization workflow on top of the cost-aware `ResearchBacktester` to detect and mitigate
overfitting. Static grid search produced top MA combinations with Sharpe 5.36 on 30 days
that collapsed to -0.43 over 6 months out-of-sample. Rolling in-sample/out-of-sample
optimization is required before any parameter set can be trusted.

Current state (after TASK-014):
- `bot/core/research_backtester.py` fully implemented with `net_annualized_sharpe_ratio`.
- `scripts/backtest.py`, `scripts/backtest_run.py`, `scripts/optimize_ma.py` wired to use
  ResearchBacktester with `--engine research` (default).
- pytest baseline: 138 tests passing (was 99, added 6 CLI engine tests in TASK-014).
- ruff: 0 errors. mypy: 0 errors.

## Implementation Instructions

### Step 1 -- Understand the codebase

Read:
1. `bot/core/research_backtester.py` -- understand the `run()` output dict and metrics.
2. `scripts/optimize_ma.py` -- understand the grid search loop structure.
3. Any existing OHLCV data loading in `bot/data/` or similar.

### Step 2 -- Create bot/core/walk_forward.py

Implement a walk-forward orchestrator module with:
- `WalkForwardSplitter` class or function that splits an OHLCV series into successive
  (in-sample, out-of-sample) window pairs given:
  - in_sample_length (e.g., 30 days in candles)
  - out_of_sample_length (e.g., 10 days in candles)
  - step (e.g., 5 days, advance by this amount each iteration)
- `WalkForwardOptimizer` class or function that:
  - For each window pair:
    - Runs a parameter grid search on the in-sample slice via ResearchBacktester
    - Picks the best parameter set by `net_annualized_sharpe_ratio`
    - Scores that parameter set on the out-of-sample slice via ResearchBacktester
    - Records in-sample-best and out-of-sample result
  - Aggregates out-of-sample metrics:
    - Mean / median net Sharpe across windows
    - Mean / max drawdown across windows
    - Fraction of windows with positive net return
  - Returns a dict with aggregated metrics and per-window history

### Step 3 -- Create scripts/walk_forward.py

A new CLI script that:
- Accepts arguments: symbol, timeframe, in-sample-length, out-of-sample-length, step,
  parameter-grid config (or strategy name to use default grid from optimize_ma.py)
- Calls `WalkForwardOptimizer` to run the optimization
- Prints a report with:
  - Per-window summary: in-sample-best parameters, in-sample Sharpe, out-of-sample Sharpe
  - Aggregated out-of-sample stats
  - Warnings if overfitting is detected (e.g., in-sample Sharpe >> out-of-sample Sharpe)
- Returns structured result dict

### Step 4 -- Add tests

Create `tests/test_walk_forward.py` with:
- A test for `WalkForwardSplitter` that exercises window boundaries and step behavior
  against a known fixture of OHLCV data.
- A test for the full walk-forward end-to-end using a small synthetic OHLCV series
  (e.g., 100 candles) and a minimal parameter grid (2-3 fast/slow MA pairs).
  Verify:
  - Correct number of windows
  - Result dict contains expected aggregated fields
  - Out-of-sample aggregates are computed correctly

### Step 5 -- Quality gates

After all changes, run in this exact order:
1. `python scripts/validate.py` -- must exit 0.
2. `pytest` -- must pass all tests (baseline was 138, expect ~142-145 with new walk-forward tests).
3. `ruff check .` -- must report 0 errors.
4. `mypy bot/` -- must report 0 errors.

## Hard constraints

- Do NOT modify: `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`, `ruff.toml`.
- Walk-forward must use `ResearchBacktester` (cost-aware) for BOTH in-sample and out-of-sample;
  do NOT use the naive `Backtester`.
- Do NOT modify `ResearchBacktester`'s public interface or output keys.
- Do NOT change default risk parameters or strategy defaults.
- Do NOT commit. Do NOT push.

## Required output

Report:
- Every file changed or created (with a one-line description).
- Every command executed and its result.
- Before/after error counts for ruff and mypy.
- Final pytest count (e.g., "142/142 PASSED").
- Summary of walk-forward design decisions (window selection, aggregation method, etc.).
