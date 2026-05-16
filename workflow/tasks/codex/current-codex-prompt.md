# Codex Task: TASK-011

## Task Summary

Add a dedicated automated test suite for `dashboard_server.py`. The dashboard is currently operative locally but has no automated test coverage. This task adds smoke tests that exercise the HTTP endpoints without requiring a live Binance connection.

## Objective

Create `tests/test_dashboard.py` with pytest-compatible smoke tests for the dashboard HTTP endpoints. Tests must:
- Not require a running Binance connection
- Not require real API keys
- Not start the full TradingEngine loop
- Mock or stub any Binance API calls
- Test the HTTP layer only (endpoints, response codes, basic response structure)

## Acceptance Criteria

- `python scripts/validate.py` exits 0
- pytest passes with the new tests included (baseline: 94 → 100+ tests expected)
- `tests/test_dashboard.py` exists
- At minimum, these endpoints return HTTP 200 in test mode:
  - GET `/` (dashboard HTML)
  - GET `/api/status`
  - GET `/api/portfolio`
  - GET `/api/config`
- Tests use `httpx` or `starlette.testclient`; mock Binance API calls
- Tests do not start the full TradingEngine loop
- ruff and mypy pass on the new test file

## Constraints

**DO NOT:**
- Modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`, `Dockerfile`, `.dockerignore`, `requirements.txt`, `config.yaml`, `.env`, `.gitignore`, `mypy.ini`
- Modify `dashboard_server.py` unless absolutely necessary (small, non-behavioral changes only; document if changed)
- Add runtime dependencies to `requirements.txt`
- Commit or push

**DO:**
- Create `tests/test_dashboard.py` only
- Use existing test patterns in `tests/` as reference
- Add test-only dependencies to `requirements-dev.txt` if needed (e.g., httpx)
- Report every changed file and every command executed

## Key Files

- `dashboard_server.py` (read-only; understand the FastAPI app structure and endpoints)
- `tests/` (reference existing test patterns)
- `tests/test_dashboard.py` (new file to create)
- `requirements-dev.txt` (update only if new test deps needed)

## Implementation Guidance

1. Inspect `dashboard_server.py` to understand the FastAPI app structure and endpoints
2. Check if `httpx` is already in `requirements-dev.txt`
3. Create `tests/test_dashboard.py` with:
   - Async test fixtures for the FastAPI TestClient or httpx AsyncClient
   - Mock the TradingEngine and any Binance API calls
   - Tests for the 4 required endpoints (/, /api/status, /api/portfolio, /api/config)
   - Each test should verify HTTP 200 response
4. Ensure tests follow pytest + pytest-asyncio conventions
5. Run `python scripts/validate.py` to verify all gates pass
6. Report all changed files and command outputs

## Success Criteria

- `python scripts/validate.py` exits 0
- pytest count increases from baseline
- ruff and mypy pass on new test file
- All 4 required endpoints tested and return HTTP 200
