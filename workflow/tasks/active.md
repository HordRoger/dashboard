## TASK-ID: TASK-016

State: REVIEW_PASSED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T017 -- feature.md F005, F006, F007, F008, NON_FUNCTIONAL_REQUIREMENTS
Source File: feature.md
Created At: 2026-05-17
Claimed At: 2026-05-17

### Objective

Add a multi-timeframe trend-filter wrapper that decorates any existing `Strategy` to gate
its signals against a higher-timeframe trend confirmation. Naive single-timeframe signals
on BTC 1h suffer whipsaw in chop and fade against strong trends; gating with a slower
EMA on a higher timeframe should reduce noise without altering the underlying strategy
logic. The wrapper follows the decorator pattern over `bot/strategies/base.py:Strategy`,
preserving the wrapped strategy's signal type and confidence semantics.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- A new module (e.g., `bot/strategies/trend_filter.py`) defines a `TrendFilterStrategy`
  (or equivalent decorator class) that:
  - wraps any `Strategy` instance,
  - accepts a higher-timeframe parameter (e.g., `htf_timeframe: str`, default `"4h"`) and
    an EMA period (e.g., `htf_ema_period: int`, default `50`),
  - computes the higher-timeframe EMA via resampling the input OHLCV (or via a separately
    supplied higher-timeframe series, document the chosen contract),
  - returns the wrapped strategy's signal unchanged when the higher-timeframe trend agrees
    (BUY allowed only if HTF price > HTF EMA, SELL allowed only if HTF price < HTF EMA),
  - returns HOLD (with confidence 0 or the wrapped confidence, whichever is consistent
    with `Signal`) when the higher-timeframe trend disagrees.
- The wrapped strategy's public surface (`Strategy.generate_signal` signature, `Signal`
  dataclass) is unchanged.
- A new test verifies: (a) BUY pass-through when HTF trend is up, (b) BUY downgraded to
  HOLD when HTF trend is down, (c) SELL pass-through when HTF trend is down, (d) SELL
  downgraded to HOLD when HTF trend is up, (e) HOLD pass-through in all conditions.
- `ruff check .` and `mypy bot/` report 0 errors after changes.
- No existing strategy module is modified beyond adding the wrapper export.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`,
  `ruff.toml`.
- Do not alter the `Strategy` ABC contract or the `Signal` dataclass.
- Do not modify existing strategies' internal logic; the wrapper composes, it does not
  refactor.
- Do not change default config values for existing strategies.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `bot/strategies/trend_filter.py` -- new wrapper module
- `bot/strategies/__init__.py` -- export the new wrapper if it follows current export style
- `bot/strategies/base.py` -- read only (ABC and Signal contract)
- `bot/indicators/technical.py` -- read only (EMA helper)
- `tests/` -- new tests for the five gating cases

### Lifecycle Log

- Generated from feature.md T017 at 2026-05-17
- Claimed at 2026-05-17 by architect (orchestrator).
