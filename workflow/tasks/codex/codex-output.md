# Codex Output — TASK-018

## Status: CODEX_DONE

## Files Created or Modified

1. `bot/strategies/regime_router.py` — NEW: RegimeRouterStrategy composing trend/range sub-strategies via ADX routing
2. `bot/indicators/technical.py` — MODIFIED: added `adx()` helper (Wilder smoothing, standard formula)
3. `bot/strategies/__init__.py` — MODIFIED: added RegimeRouterStrategy export
4. `tests/test_regime_router.py` — NEW: 13 tests covering routing, confidence, ADX helper, edge cases

## Commands Executed

```
python scripts/validate.py
```

## Validation Results

- pytest: 171 passed (no regressions, 13 new tests added)
- ruff: 0 errors
- mypy: 0 errors (39 source files)
- validate.py exit code: 0

## Acceptance Criteria

1. [PASS] validate.py exits 0
2. [PASS] pytest 171 passed, no regressions
3. [PASS] RegimeRouterStrategy:
   - trend_strategy/range_strategy constructor args with correct defaults
   - adx_period=14, trend_threshold=25, range_threshold=20
   - ADX computed via Wilder smoothing from technical.py
   - ADX > 25 → trend strategy signal
   - ADX < 20 → range strategy signal
   - 20 ≤ ADX ≤ 25 → HOLD confidence=0.0
   - insufficient data → HOLD confidence=0.0
4. [PASS] Strategy ABC conformed to
5. [PASS] RegimeRouterStrategy exported in __init__.py
6. [PASS] test_regime_router.py covers cases a-e
7. [PASS] ruff 0 errors
8. [PASS] mypy 0 errors

## Deviations

None.
