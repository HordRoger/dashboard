# Pending Tasks

## TASK-ID: TASK-001

State: COMPLETED
Priority: MEDIUM
Type: TEST
Owner: UNASSIGNED
Source Feature: NON_FUNCTIONAL_REQUIREMENTS (Maintainability)
Source File: feature.md
Started At: 2026-05-11
Completed At: 2026-05-11

### Objective

Create `scripts/validate.py` - a single command that runs all three local quality gates
in sequence: pytest, ruff check ., and mypy bot/. Each gate is clearly labeled in output.
The script exits non-zero if any gate fails.

This is tooling/maintenance only. No trading logic, strategies, risk parameters,
exchange behavior, or secrets are touched.

### Acceptance Criteria

- `scripts/validate.py` exists and is runnable via `python scripts/validate.py` from the project root.
- Running the script invokes pytest (respecting pytest.ini: testpaths=tests, asyncio_mode=strict).
- Running the script invokes `ruff check .` (respecting ruff.toml).
- Running the script invokes `mypy bot/`.
- Each gate's label and result are printed to stdout.
- Exit code is 0 only when all three gates pass.
- Exit code is non-zero when any gate fails.
- The script uses `sys.executable` so it inherits the active Python interpreter (venv-compatible).
- No modification to any existing file in `bot/`, `tests/`, `scripts/` (if any), config files, or workflow files.

### Constraints

- Create `scripts/validate.py` only - do not modify any existing file.
- Do not modify trading logic, strategies, risk management, or exchange code.
- Do not touch `.env` or any secrets file.
- Do not modify `bot/`, `tests/`, `pytest.ini`, `ruff.toml`, or `requirements.txt`.
- Do not modify workflow files.
- Do not commit.
- Do not push.

### Files Likely Involved

- `scripts/validate.py` - new file to create
- `scripts/__init__.py` - create only if required for the directory

### Lifecycle Log

- Generated from feature.md NON_FUNCTIONAL_REQUIREMENTS at 2026-05-11


