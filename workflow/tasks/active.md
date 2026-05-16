# Active Task

## TASK-ID: TASK-011

State: REVIEW_PASSED
Priority: MEDIUM
Type: TEST
Owner: codex
Source Feature: T012 -- feature.md F013
Source File: feature.md
Created At: 2026-05-16
Claimed At: 2026-05-16

### Objective

Add a dedicated automated test suite for `dashboard_server.py`. The dashboard is
currently operative locally but has no automated test coverage. This task adds smoke
tests that exercise the HTTP endpoints without requiring a live Binance connection.

Note: Docker packaging of the dashboard is deferred to a follow-up; this task covers
tests only.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with the new tests included (previous 94 tests unaffected).
- `tests/test_dashboard.py` (or equivalent) exists.
- At minimum, the following endpoints return HTTP 200 in test mode:
  - GET `/` (dashboard HTML)
  - GET `/api/status`
  - GET `/api/portfolio`
  - GET `/api/config`
- Tests use `httpx` (already a dev dependency via pytest-asyncio ecosystem) or
  `starlette.testclient` / similar; mock or stub any Binance API calls.
- Tests do not require a running Binance connection or real API keys.
- Tests do not start the full TradingEngine loop; they test the HTTP layer only.
- ruff and mypy pass on the new test file.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `config.yaml`, `.env`,
  `.gitignore`, `mypy.ini`.
- Do not modify `dashboard_server.py` unless a small, non-behavioral change is
  required to make it testable (e.g., extracting app instance). If modification
  is required, document the change and its rationale.
- Add test-only dependencies to `requirements-dev.txt` only if not already present.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `tests/test_dashboard.py` -- new file
- `dashboard_server.py` -- read only (possible minor refactor if required)
- `requirements-dev.txt` -- add `httpx` if not already present

### Lifecycle Log

- Generated from feature.md T012 by architect (IDLE) at 2026-05-16.
- Claimed at 2026-05-16 by architect during /start-work execution.
- Transitioned to CODEX_RUNNING at 2026-05-16.
