# Codex Output — TASK-017

## Status: CODEX_DONE

Completed At: 2026-05-17

## Files Modified

1. `bot/core/engine.py` — Added `_compute_vol_aware_fraction()` method and wired it into
   the order-sizing path in `run_once()`. Added `risk_params` constructor parameter.
   Added imports: `math`, `numpy`.

2. `tests/test_vol_sizing.py` — NEW. 5 tests covering:
   - `test_vol_aware_sizing_high_vol_regime`: high-vol -> smaller fraction
   - `test_vol_aware_sizing_low_vol_regime`: low-vol -> fraction within [0.01, 0.50]
   - `test_vol_aware_sizing_with_zero_volatility_target`: vol_target=0 -> None (fallback)
   - `test_vol_aware_sizing_insufficient_lookback`: < 20 candles -> None (fallback)
   - `test_vol_aware_sizing_clamping`: very low vol -> fraction clamped to 0.50

## Commands Executed

```
python scripts/validate.py
```

Output:
- pytest: 176 passed, 1 warning in 3.08s (171 baseline + 5 new)
- ruff: All checks passed!
- mypy: Success: no issues found in 39 source files
- EXIT CODE: 0 -- PASS all gates passed

## Implementation Summary

- Lookback window: 20 candles (default, documented in code)
- Annualization: sqrt(365 * 24) -- assumes 1h candles (documented in code)
- Clamp bounds: [0.01, 0.50] (documented in code)
- Fallback conditions: vol_target <= 0, < 20 candles, realized_vol <= 0
- RiskManager gate still enforced AFTER vol-target sizing

## Deviations from Acceptance Criteria

None. All 9 acceptance criteria satisfied.
