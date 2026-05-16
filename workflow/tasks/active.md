# Active Work Queue

## TASK-ID: TASK-008

State: REVIEW_PASSED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T009 -- feature.md F004, NON_FUNCTIONAL_REQUIREMENTS
Source File: feature.md
Created At: 2026-05-16
Claimed At: 2026-05-16

### Objective

Add `net_annualized_sharpe_ratio` to `ResearchBacktester` output. This metric is the
canonical live-readiness instrument per D010/D011 Gate 1. It must be computed from the
net equity curve (after fees and slippage), annualized using the same timeframe-aware
scaling already used in the standard backtester.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- `ResearchBacktester.run()` returns a dict that includes the key
  `net_annualized_sharpe_ratio` (float).
- The value is computed from the net equity path (not gross).
- The annualization factor uses the same timeframe-to-periods scaling as the standard
  `Backtester` (verify in code before replicating).
- `scripts/backtest.py` (or the relevant entry point for research mode) prints
  `net_annualized_sharpe_ratio` in its output report.
- A new or updated test asserts that the field exists and is a float in the result dict.
- Existing output keys (`gross_return_pct`, `net_return_pct`, etc.) are unchanged.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements*.txt`, `config.yaml`, `.env`,
  `.gitignore`, `mypy.ini`.
- Do not change existing ResearchBacktester output keys.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `bot/core/research_backtester.py` -- add net Sharpe computation
- `scripts/backtest.py` -- print new metric in report
- `tests/` -- new or updated test asserting the field exists
