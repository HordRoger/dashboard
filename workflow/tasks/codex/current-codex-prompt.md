# Codex Task: TASK-009 — Harden live order execution retries

## Context

trading-bot is a cryptocurrency trading bot supporting Binance spot markets. It has retry logic with exponential backoff for OHLCV data fetches (3 attempts, 2s base) but order placement fails immediately on transient errors. This task hardens the live order execution path by adding the same retry pattern to order placement.

## Objective

Add retry logic with exponential backoff to live order placement in `BinanceExchange.place_order()`. The retry pattern must match the existing OHLCV retry implementation.

## Acceptance Criteria

1. `python scripts/validate.py` exits 0 (all three gates green: pytest, ruff, mypy).
2. pytest passes with no regressions (current baseline: 103 tests).
3. `BinanceExchange.place_order()` retries on transient ccxt errors:
   - `ccxt.NetworkError`
   - `ccxt.ExchangeNotAvailable`
   - `ccxt.RequestTimeout`
4. Max 3 attempts, exponential backoff with 2s base (same as OHLCV retry).
5. Permanent errors do NOT retry and propagate immediately:
   - `ccxt.InsufficientFunds`
   - `ccxt.InvalidOrder`
   - `ccxt.AuthenticationError`
6. Each retry attempt is logged at WARNING level with attempt number and error message.
7. A new test mocks the ccxt client to raise a transient error on the first call and succeed on the second; verifies that the order is placed and no exception is raised.
8. A new test verifies that a permanent error propagates without retry.

## Implementation Guide

### Step 1: Locate the reference retry pattern

- Find the OHLCV retry implementation in `bot/exchanges/` (likely in a method like `fetch_ohlcv()` or similar).
- Note: the exact retry logic (attempt counter, sleep backoff, error classification).

### Step 2: Modify `BinanceExchange.place_order()`

- Wrap the order placement call (the ccxt API call) in a retry loop.
- Use the same attempt/backoff pattern as OHLCV.
- On each transient error, log a WARNING with the attempt number and error.
- On permanent errors, let them propagate immediately (no retry).

### Step 3: Add tests

- Create or extend `tests/test_binance_exchange.py` with two new tests:
  1. `test_place_order_retries_on_transient_error()` — mock the ccxt client to raise a transient error on the first call, then succeed on the second; assert the order is placed.
  2. `test_place_order_does_not_retry_on_permanent_error()` — mock the ccxt client to raise a permanent error; assert the error propagates immediately without retry.

### Step 4: Verify

- Run `python scripts/validate.py` — must exit 0.
- Run `pytest` — must pass (no regressions).
- Check `git status --short` — only bot/exchanges/binance_exchange.py and tests/ should be modified.

## Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`, `Dockerfile`, `.dockerignore`, `requirements*.txt`, `config.yaml`, `.env`, `.gitignore`, `mypy.ini`, or any file outside the allowed list.
- Do not modify `PaperExchange` or the OHLCV retry logic — reuse the same pattern, don't refactor.
- Do not commit. Do not push.

## Files to Modify

- `bot/exchanges/binance_exchange.py` — add retry wrapper to `place_order()`
- `tests/test_binance_exchange.py` (or new file) — add 2 tests

## Output

Report every changed file and every command executed. Include:
- File paths of modified/created files
- A brief description of the change
- Command(s) run to verify (pytest, validate.py, git status)
- Test count before/after (should be 103 + 2 = 105)
