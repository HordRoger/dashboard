## TASK-ID: TASK-015

State: REVIEW_PASSED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T016 -- feature.md F003, F004, F012, NON_FUNCTIONAL_REQUIREMENTS (Performance / readiness)
Source File: feature.md
Created At: 2026-05-17
Claimed At: 2026-05-17

### Objective

Add a walk-forward optimization workflow on top of the cost-aware `ResearchBacktester`.
Static grid search produced top MA combinations with Sharpe 5.36 on 30 in-sample days that
collapsed to -0.43 over a 6-month out-of-sample window, confirming severe overfitting.
Rolling in-sample / out-of-sample optimization is required before any parameter set can be
trusted as robust. The deliverable is a new walk-forward driver (CLI script + reusable
helper) that selects parameters on a rolling in-sample window, scores them on the next
out-of-sample window, advances, and reports out-of-sample-only aggregated metrics.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- A new module (e.g., `bot/core/walk_forward.py`) implements walk-forward orchestration:
  - splits an OHLCV series into successive (in-sample, out-of-sample) windows of
    configurable length and step,
  - for each window, runs a parameter search through `ResearchBacktester` on the in-sample
    slice, picks the best parameter set by `net_annualized_sharpe_ratio`,
  - scores the chosen parameters on the out-of-sample slice through `ResearchBacktester`,
  - aggregates out-of-sample metrics (mean / median net Sharpe, mean / max drawdown,
    fraction of windows with positive net return).
- A new CLI script (e.g., `scripts/walk_forward.py`) exposes the workflow with arguments
  for symbol, timeframe, in-sample length, out-of-sample length, step, parameter grid
  (or a strategy-specific config), and produces a printed report plus a structured
  result dict.
- A new or updated test exercises the splitter with a known fixture and verifies window
  boundaries and aggregate computation; another test runs walk-forward end-to-end with a
  small synthetic OHLCV series and a minimal grid, asserting that the result dict contains
  the expected aggregated fields.
- Walk-forward output report explicitly distinguishes in-sample-best parameters per window
  from the aggregated out-of-sample metrics.
- `ruff check .` and `mypy bot/` report 0 errors after changes.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`,
  `ruff.toml`.
- Walk-forward must use `ResearchBacktester` (cost-aware) for both in-sample selection and
  out-of-sample scoring; do not use the naive `Backtester` for either phase.
- Do not modify `ResearchBacktester`'s public interface or output keys.
- Do not change default risk parameters or strategy defaults.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `bot/core/walk_forward.py` -- new file: window splitter, selector, aggregator
- `scripts/walk_forward.py` -- new CLI driver
- `bot/core/research_backtester.py` -- read only
- `tests/` -- new tests for splitter, aggregator, and end-to-end walk-forward

### Lifecycle Log

- Generated from feature.md T016 at 2026-05-17
- Claimed at 2026-05-17 by architect (orchestrator).
