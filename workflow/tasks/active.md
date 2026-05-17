## TASK-ID: TASK-014

State: REVIEW_PASSED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T015 -- feature.md F003, F004, NON_FUNCTIONAL_REQUIREMENTS (Performance / readiness, D011 Gate 1)
Source File: feature.md
Created At: 2026-05-17
Claimed At: 2026-05-17

### Objective

Cable `ResearchBacktester` into the CLI as the canonical backtest tool so that command-line
parameter exploration is cost-aware. Today `scripts/backtest.py`, `scripts/backtest_run.py`,
and `scripts/optimize_ma.py` use the naive `Backtester` (no fees, no slippage), so every
parameter choice and Sharpe estimate produced from the CLI is blind to costs. Wiring
`ResearchBacktester` (which already exposes `net_annualized_sharpe_ratio` per TASK-008)
into the CLI provides the realistic baselining required by D011 Gate 1 without removing the
existing naive `Backtester` (it is preserved for educational / dashboard parity use).

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions (current baseline: 99 tests).
- `scripts/backtest.py` exposes a CLI flag (e.g., `--engine research` / `--engine simple`,
  default `research`) that routes execution through `ResearchBacktester` when the research
  engine is selected, and prints `gross_return_pct`, `net_return_pct`, `total_fees_paid`,
  `total_slippage_cost`, `turnover_ratio`, `max_drawdown_pct`, `annualized_volatility_pct`,
  and `net_annualized_sharpe_ratio` in the output report.
- `scripts/backtest_run.py` (live-OHLCV path) supports the same `--engine` flag with the
  same defaults.
- `scripts/optimize_ma.py` ranks grid-search combinations by `net_annualized_sharpe_ratio`
  produced by `ResearchBacktester` (still allow `--engine simple` as a fallback) and the
  printed ranking column is the net Sharpe (cost-aware) value.
- A new or updated test asserts that invoking `scripts/backtest.py` with `--engine research`
  produces a report dict / output containing the cost-aware metrics listed above.
- A new or updated test asserts that `scripts/optimize_ma.py` with the default engine routes
  through `ResearchBacktester` (assert via mock / call inspection).
- The naive `Backtester` (`bot/core/backtester.py`) remains importable and behaviorally
  unchanged; only the CLI entry points are switched.
- `ruff check .` and `mypy bot/` report 0 errors after changes.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`,
  `ruff.toml`.
- Do not change `ResearchBacktester`'s public interface or its output keys.
- Do not remove or rename `bot/core/backtester.py`; keep both engines coexisting.
- Do not change default risk parameters or fee / slippage defaults.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `scripts/backtest.py` -- add `--engine` flag, route through `ResearchBacktester`
- `scripts/backtest_run.py` -- add `--engine` flag, route through `ResearchBacktester`
- `scripts/optimize_ma.py` -- rank by net annualized Sharpe via `ResearchBacktester`
- `bot/core/research_backtester.py` -- read only (canonical engine)
- `bot/core/backtester.py` -- read only (legacy engine; preserved unchanged)
- `tests/` -- new or updated tests for CLI engine routing and net-Sharpe ranking

### Lifecycle Log

- Generated from feature.md T015 at 2026-05-17
- Claimed at 2026-05-17 by architect (orchestrator).
