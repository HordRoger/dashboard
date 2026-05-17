# Codex Prompt — TASK-018

## Context

Project root: `C:\Users\paolo\WORKSPACCIO\PROJECTS\trading-bot`
Task ID: TASK-018
Type: FEATURE
Priority: HIGH

## Objective

Add an ADX-based regime router strategy (`RegimeRouterStrategy`) that selects an
appropriate sub-strategy based on the current market regime. ADX-based routing (trend
strategy when ADX > 25, range strategy when ADX < 20, HOLD in the transition zone
20 <= ADX <= 25) combines the strengths of momentum and mean-reversion approaches.
The router is itself a `Strategy` and composes existing strategies without modifying them.

## Acceptance Criteria

1. `python scripts/validate.py` exits 0 (pytest + ruff + mypy all green).
2. pytest passes with no regressions.
3. New module `bot/strategies/regime_router.py` defines `RegimeRouterStrategy` that:
   - Accepts a `trend_strategy` (default: `MACrossoverStrategy`) and a `range_strategy`
     (default: `MeanReversionStrategy`) as constructor arguments.
   - Accepts `adx_period: int` (default 14), `trend_threshold: float` (default 25),
     `range_threshold: float` (default 20) as constructor arguments.
   - Computes ADX on the input OHLCV DataFrame using `bot/indicators/technical.py`.
     If ADX is not yet in `technical.py`, add a thin helper implementing Wilder smoothing
     (standard ADX formula: +DM, -DM, TR, Wilder-smoothed ATR, +DI, -DI, DX, ADX).
   - Emits `trend_strategy.generate_signal(ohlcv)` when the last ADX value > `trend_threshold`.
   - Emits `range_strategy.generate_signal(ohlcv)` when the last ADX value < `range_threshold`.
   - Emits HOLD with confidence 0.0 when `range_threshold <= ADX <= trend_threshold`.
   - Emits HOLD with confidence 0.0 when insufficient data to compute ADX.
4. `RegimeRouterStrategy` conforms to the `Strategy` ABC (same `generate_signal` signature,
   returns `Signal`).
5. `bot/strategies/__init__.py` exports `RegimeRouterStrategy` following the existing style.
6. New test file `tests/test_regime_router.py` covers at minimum:
   a. ADX > 25: routes to trend sub-strategy and forwards its signal (including confidence).
   b. ADX < 20: routes to range sub-strategy and forwards its signal.
   c. 20 <= ADX <= 25: returns HOLD with confidence 0.
   d. Router preserves the sub-strategy's confidence value when forwarding.
   e. If ADX helper was added to `technical.py`: unit-test it with a known synthetic series.
7. `ruff check .` reports 0 errors.
8. `mypy bot/` reports 0 errors.

## Implementation Notes

- Read `bot/strategies/base.py` first — understand `Strategy` ABC and `Signal` dataclass.
- Read `bot/indicators/technical.py` — check if `adx()` already exists before adding it.
- Read `bot/strategies/__init__.py` — match existing export style.
- Read `bot/strategies/ma_crossover.py` and `bot/strategies/mean_reversion.py` for style
  reference and to understand constructor signatures for default sub-strategies.
- The `generate_signal` method must match the ABC signature exactly.
- For the ADX helper (if needed): implement as a standalone function `adx(ohlcv, period=14)`
  returning a `pd.Series` of ADX values indexed like `ohlcv`. Return NaN for early rows
  with insufficient data (standard warm-up = 2 * period).
- Construct minimal synthetic OHLCV DataFrames in tests with enough rows for ADX warm-up.
- Use `unittest.mock.MagicMock` or a stub `Strategy` to control sub-strategy returns in tests.

## Constraints

- Do NOT modify: `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`, `ruff.toml`.
- Do NOT alter the `Strategy` ABC contract or the `Signal` dataclass fields.
- Do NOT modify existing strategies' internal logic; the router composes, it does not refactor.
- Do NOT change default config values for existing strategies.
- Do NOT commit. Do NOT push.

## Files to Create or Modify

- `bot/strategies/regime_router.py` -- NEW
- `bot/strategies/__init__.py` -- MODIFY (add export)
- `bot/indicators/technical.py` -- MODIFY only if ADX helper is missing (add `adx()`)
- `tests/test_regime_router.py` -- NEW

## Verification Commands

```bash
cd C:/Users/paolo/WORKSPACCIO/PROJECTS/trading-bot
python scripts/validate.py
```

Expected: all three gates (pytest, ruff, mypy) print PASS and exit code is 0.

## Report Format

After completing implementation, report:
1. Every file created or modified (path + brief description of change).
2. Every command executed and its output summary.
3. Final validate.py output (pass/fail per gate and exit code).
4. Any deviation from the acceptance criteria and the reason.
