# Codex Prompt — TASK-008 (CORRECTION)

## Context

- Task ID: TASK-008
- Correction cycle: 1 (prior run was CODEX_RUNNING and did not complete)
- Project root: C:\Users\paolo\WORKSPACCIO\PROJECTS\trading-bot

## Objective

Add `net_annualized_sharpe_ratio` to `ResearchBacktester` output. This metric is the
canonical live-readiness instrument per D010/D011 Gate 1. It must be computed from the
net equity curve (after fees and slippage), annualized using the same timeframe-aware
scaling already used in the standard backtester.

## Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions (current baseline: 99 tests passing after TASK-007).
- `ResearchBacktester.run()` returns a dict that includes the key
  `net_annualized_sharpe_ratio` (float).
- The value is computed from the net equity path (not gross).
- The annualization factor uses the same timeframe-to-periods scaling as the standard
  `Backtester` (verify in code before replicating).
- `scripts/backtest.py` (or the relevant entry point for research mode) prints
  `net_annualized_sharpe_ratio` in its output report.
- A new or updated test asserts that the field exists and is a float in the result dict.
- Existing output keys (`gross_return_pct`, `net_return_pct`, etc.) are unchanged.

## Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements*.txt`, `config.yaml`, `.env`,
  `.gitignore`, `mypy.ini`.
- Do not change existing ResearchBacktester output keys.
- Do not commit. Do not push.
- Report every changed file and every command executed.

## Files Likely Involved

- `bot/core/research_backtester.py` -- add net Sharpe computation
- `scripts/backtest.py` -- print new metric in report
- `tests/` -- new or updated test asserting the field exists

## Prior Run Notes

- Prior Codex run entered CODEX_RUNNING state but did not produce a CODEX_DONE result.
- No review failure reasons exist (run was interrupted, not reviewed).
- Treat this as a fresh implementation attempt with full task spec above.
- Verify current test count before running (`pytest --collect-only -q`) to establish
  the correct baseline (expected: 99 tests from TASK-007).
- After implementation, run `python scripts/validate.py` and confirm exit 0.
