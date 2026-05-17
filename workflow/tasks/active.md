## TASK-ID: TASK-018

State: REVIEW_PASSED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T019 -- feature.md F005, F006, F008
Source File: feature.md
Created At: 2026-05-17
Claimed At: 2026-05-17

### Objective

Add an ADX-based regime router strategy that selects an appropriate sub-strategy based on
the current market regime. No mechanism exists today to disable strategies incompatible
with the current regime. ADX-based routing (trend strategy when ADX > 25, range strategy
when ADX < 20, HOLD in the transition zone 20 <= ADX <= 25) is a low-cost way to combine
the strengths of momentum and mean-reversion approaches. The router is itself a `Strategy`
and composes existing strategies; it does not modify them.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- A new module `bot/strategies/regime_router.py` defines `RegimeRouterStrategy` that:
  - accepts a trend sub-strategy (default: `MACrossoverStrategy`) and a range sub-strategy
    (default: `MeanReversionStrategy`),
  - computes ADX on the input OHLCV with a configurable period (default 14),
  - emits the trend sub-strategy's signal when ADX > `trend_threshold` (default 25),
  - emits the range sub-strategy's signal when ADX < `range_threshold` (default 20),
  - emits HOLD with confidence 0 when ADX is in `[range_threshold, trend_threshold]`,
  - exposes its thresholds and ADX period via constructor parameters.
- The router conforms to the `Strategy` ABC (same `generate_signal` signature, returns `Signal`).
- ADX is sourced from `bot/indicators/technical.py` if already present; otherwise add a
  thin helper there (Wilder smoothing, standard ADX formula) and unit-test it.
- New tests verify: (a) ADX > 25 routes to trend sub-strategy, (b) ADX < 20 routes to
  range sub-strategy, (c) 20 <= ADX <= 25 returns HOLD, (d) router preserves confidence.
- `ruff check .` and `mypy bot/` report 0 errors after changes.
- No existing strategy module is modified beyond export hookup.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`, `ruff.toml`.
- Do not alter the `Strategy` ABC contract or the `Signal` dataclass.
- Do not modify existing strategies' internal logic.
- Do not change default config values for existing strategies.
- Do not commit. Do not push.

### Files Likely Involved

- `bot/strategies/regime_router.py` -- new router strategy
- `bot/strategies/__init__.py` -- export the new strategy
- `bot/strategies/base.py` -- read only
- `bot/indicators/technical.py` -- read only or thin ADX helper addition
- `bot/strategies/ma_crossover.py` -- read only
- `bot/strategies/mean_reversion.py` -- read only
- `tests/` -- new tests

### Lifecycle Log

- Generated from feature.md T019 at 2026-05-17
- Claimed at 2026-05-17 by architect (orchestrator).
