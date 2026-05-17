# Codex Prompt — TASK-017

## Context

Project root: `C:\Users\paolo\WORKSPACCIO\PROJECTS\trading-bot`
Task ID: TASK-017
Type: FEATURE
Priority: MEDIUM

## Objective

Wire `RiskParams.volatility_target` into the engine order-sizing path so that position
size is regime-aware. Currently the engine uses a fixed `order_fraction` (default 10%)
regardless of realized volatility. When `volatility_target > 0`, the engine must compute
a sizing fraction of `vol_target / realized_vol`, clamped to `[0.01, 0.50]`. When
`volatility_target` is unset or zero, behavior must be identical to current behavior.

## Acceptance Criteria

1. `python scripts/validate.py` exits 0 (pytest + ruff + mypy all green).
2. pytest passes with no regressions (current baseline: 171 tests).
3. When `volatility_target > 0`:
   - Realized volatility is computed as annualized std dev of log returns over a
     configurable lookback window (default lookback = 20 candles, document in code).
   - Sizing fraction = `volatility_target / realized_volatility`.
   - Fraction is clamped to `[0.01, 0.50]` (document these bounds in code).
   - This fraction replaces `order_fraction` for both paper and live execution branches.
4. When `volatility_target` is 0, unset, or None:
   - Engine behavior is unchanged — uses `order_fraction` exactly as today.
5. RiskManager gating (TASK-006) is still enforced AFTER vol-target sizing.
6. New test: high-vol vs low-vol synthetic OHLCV series → fraction is larger in low-vol
   regime, smaller in high-vol regime; both respect `[0.01, 0.50]` clamp bounds.
7. New test: with `volatility_target = 0`, order size matches legacy `order_fraction` exactly.
8. `ruff check .` reports 0 errors.
9. `mypy bot/` reports 0 errors.

## Implementation Notes

1. Read `bot/risk/risk_manager.py` first — find the exact field name and type of
   `RiskParams.volatility_target` (likely `float`, default 0.0).
2. Read `bot/core/engine.py` — find where `order_fraction` is used to size orders.
   The vol-sizing computation goes in that path, BEFORE the RiskManager gate call.
3. Use `numpy` or pure `pandas` for the log-return std computation — do NOT add new deps.
4. Edge case: fewer candles than the lookback window → fallback to `order_fraction`.
5. Edge case: realized_vol computes to 0 → fallback to `order_fraction`.
6. The annualization factor should match the timeframe. For a 1h candle, annualize
   by `sqrt(365 * 24)`. Document the default assumption in a code comment.

## Constraints

- Do NOT modify: `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`, `ruff.toml`.
- Do NOT change `RiskManager` public interface or its existing gates.
- Do NOT change `RiskParams.volatility_target` field name, type, or default.
- Do NOT modify the `Strategy` ABC or any individual strategy module.
- Do NOT commit. Do NOT push.

## Files to Create or Modify

- `bot/core/engine.py` -- MODIFY (add vol-target sizing in order-sizing path)
- `tests/test_vol_sizing.py` -- NEW (or add to nearest existing test file)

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
