# Active Work Queue

## TASK-ID: TASK-009

State: REVIEW_PASSED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T010 -- feature.md F002, NON_FUNCTIONAL_REQUIREMENTS
Source File: feature.md
Created At: 2026-05-16

### Objective

Add retry logic with exponential backoff to live order placement in `BinanceExchange`.
Currently retry/backoff covers OHLCV fetches (3 attempts, 2s base) but order placement
fails immediately on transient network or exchange errors. The retry pattern must match
the existing OHLCV retry implementation.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- `BinanceExchange.place_order()` retries on transient ccxt errors:
  `ccxt.NetworkError`, `ccxt.ExchangeNotAvailable`, `ccxt.RequestTimeout`.
- Max 3 attempts, exponential backoff with 2s base (matches OHLCV retry).
- Permanent errors (`ccxt.InsufficientFunds`, `ccxt.InvalidOrder`,
  `ccxt.AuthenticationError`) are NOT retried -- they propagate immediately.
- Each retry attempt is logged at WARNING level with attempt number and error.
- A new test mocks the ccxt client to raise a transient error on the first call and
  succeed on the second; verifies that the order is placed and no exception is raised.
- A new test verifies that a permanent error propagates without retry.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements*.txt`, `config.yaml`, `.env`,
  `.gitignore`, `mypy.ini`.
- Do not modify `PaperExchange` or the OHLCV retry logic (reuse pattern, don't refactor).
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `bot/exchanges/binance_exchange.py` -- add order placement retry
- `tests/` -- new tests for retry and non-retry behavior
