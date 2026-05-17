# Codex Prompt — TASK-016

## Context

Project root: `C:\Users\paolo\WORKSPACCIO\PROJECTS\trading-bot`
Task ID: TASK-016
Type: FEATURE
Priority: HIGH

## Objective

Add a multi-timeframe trend-filter wrapper (`TrendFilterStrategy`) that decorates any
existing `Strategy` to gate its signals against a higher-timeframe trend confirmation.

Naive single-timeframe signals on BTC 1h suffer whipsaw in chop and fade against strong
trends. Gating with a slower EMA on a higher timeframe reduces noise without altering the
underlying strategy logic. The wrapper follows the decorator pattern over
`bot/strategies/base.py:Strategy`, preserving the wrapped strategy's signal type and
confidence semantics.

## Acceptance Criteria

1. `python scripts/validate.py` exits 0 (pytest + ruff + mypy all green).
2. pytest passes with no regressions (current baseline: see test count from validate.py).
3. New module `bot/strategies/trend_filter.py` defines `TrendFilterStrategy` that:
   - Wraps any `Strategy` instance as a constructor argument.
   - Accepts `htf_timeframe: str` (default `"4h"`) and `htf_ema_period: int` (default `50`).
   - Computes the higher-timeframe EMA by resampling the input OHLCV DataFrame to the
     `htf_timeframe` frequency (using pandas resample with OHLCV aggregation rules:
     open=first, high=max, low=min, close=last, volume=sum), then computes EMA on the
     resampled close using the existing EMA helper from `bot/indicators/technical.py`.
   - Compares the last available HTF close price against the last available HTF EMA value.
   - Returns the wrapped strategy's `Signal` unchanged when trend agrees:
     - BUY signal allowed only if HTF close > HTF EMA.
     - SELL signal allowed only if HTF close < HTF EMA.
   - Returns a HOLD `Signal` (with confidence 0.0) when trend disagrees or when the
     wrapped strategy already returns HOLD.
   - Documents the resampling contract in a module-level docstring (one sentence).
4. The `Strategy` ABC contract and `Signal` dataclass are unchanged.
5. `bot/strategies/__init__.py` exports `TrendFilterStrategy` following the existing
   export style.
6. New test file `tests/test_trend_filter.py` covers exactly these five cases:
   a. BUY pass-through when HTF close > HTF EMA (trend up).
   b. BUY downgraded to HOLD when HTF close < HTF EMA (trend down).
   c. SELL pass-through when HTF close < HTF EMA (trend down).
   d. SELL downgraded to HOLD when HTF close > HTF EMA (trend up).
   e. HOLD pass-through in all trend conditions (no downgrade, confidence preserved or 0).
7. `ruff check .` reports 0 errors.
8. `mypy bot/` reports 0 errors.

## Implementation Notes

- Read `bot/strategies/base.py` to understand the `Strategy` ABC and `Signal` dataclass
  before writing any code.
- Read `bot/indicators/technical.py` to find the existing EMA helper signature.
- Read `bot/strategies/__init__.py` to match the existing export style.
- Read one existing strategy (e.g., `bot/strategies/ma_crossover.py`) for style reference.
- The `generate_signal` method of `TrendFilterStrategy` must match the ABC signature
  exactly (same parameters, same return type).
- For the resampled EMA: use the pandas resample offset alias corresponding to
  `htf_timeframe` (e.g., `"4h"` in pandas >=2.2; `"4H"` alias is deprecated).
- If fewer than `htf_ema_period` resampled candles are available, return HOLD with
  confidence 0.0 (insufficient data guard).
- Use `@pytest.mark.asyncio` on async tests; use sync tests where the strategy under test
  is synchronous.
- Construct minimal synthetic OHLCV DataFrames in tests; do not load real market data.

## Constraints

- Do NOT modify: `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`,
  `ruff.toml`.
- Do NOT alter the `Strategy` ABC contract or the `Signal` dataclass fields.
- Do NOT modify existing strategies' internal logic.
- Do NOT change default config values for existing strategies.
- Do NOT commit. Do NOT push.

## Files to Create or Modify

- `bot/strategies/trend_filter.py` -- NEW
- `bot/strategies/__init__.py` -- MODIFY (add export)
- `tests/test_trend_filter.py` -- NEW

## Verification Commands (run in order)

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
