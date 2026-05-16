# Active Work Queue

## TASK-ID: TASK-006

State: REVIEW_PASSED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T007 -- feature.md F001, F009
Source File: feature.md
Created At: 2026-05-16
Claimed At: 2026-05-16

### Objective

Wire `RiskManager` into the paper trading execution path so that paper mode enforces
the same order gates as live mode. Currently `RiskManager` is called before live orders
but skipped in paper mode, meaning paper results do not reflect actual risk limits.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions (current baseline: 94 tests).
- `RiskManager.check()` (or equivalent gate) is called in the paper execution path
  before `PaperExchange.place_order()` simulates a fill.
- A new or updated test verifies that an order exceeding a risk limit (e.g.,
  `max_position_pct`) is blocked in paper mode and does NOT result in a fill.
- The live execution path is unchanged.
- No changes to the `RiskManager` public interface or default risk parameters.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`.
- Do not change risk parameter defaults or RiskManager logic itself.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `bot/core/engine.py` -- where live/paper branching likely occurs
- `bot/exchanges/paper_exchange.py` -- paper order execution
- `bot/risk/risk_manager.py` -- read only; understand the check interface
- `tests/` -- new or updated test for paper risk enforcement
