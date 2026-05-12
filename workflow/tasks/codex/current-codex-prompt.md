# Codex Implementation Prompt

## Task ID

TASK-001

## Objective

Create `scripts/validate.py` — a local quality gate runner that executes pytest,
ruff check ., and mypy bot/ in sequence, prints each gate's label and outcome,
and exits non-zero if any gate fails.

This is tooling only. Do not touch trading logic, strategies, risk management,
exchange code, secrets, or `.env`.

## Acceptance Criteria

- `scripts/validate.py` exists and runs via `python scripts/validate.py` from the project root.
- Invokes `pytest` respecting `pytest.ini` (testpaths=tests, asyncio_mode=strict).
- Invokes `ruff check .` respecting `ruff.toml`.
- Invokes `mypy bot/`.
- Prints a labeled separator before each gate (e.g. `=== GATE: pytest ===`).
- Exits 0 only when all three gates pass.
- Exits non-zero when any gate fails; lists which gates failed.
- Uses `sys.executable` to run tools — inherits the active Python interpreter and venv.
- `Path(__file__).parent.parent` is used as cwd so the script works from any location.

## Source Feature

NON_FUNCTIONAL_REQUIREMENTS (Maintainability)

## Source File

`C:\Users\paolo\WORKSPACCIO\10_PROJECTS\trading-bot\feature.md`

## Architecture Context

Python 3.12 project. Quality tooling already configured:
- pytest: `pytest.ini` (testpaths=tests, asyncio_mode=strict, cache_dir=.pytest_cache_local)
- ruff: `ruff.toml` (target py312, line-length 100, select E/F/W/I)
- mypy: listed in requirements.txt, checks `bot/` package
- .venv at `.venv/` (Windows: `.venv\Scripts\python.exe`)
- No existing `scripts/` directory

All three tools are already installed in the venv. No new dependencies needed.

## Existing Project Context

- No existing `scripts/` directory — create it.
- No Makefile, no CI pipeline yet (T001 is a separate future task).
- This script is the first step toward automating quality gates locally.

## Code Project Root

`C:\Users\paolo\WORKSPACCIO\10_PROJECTS\trading-bot\`

## Workflow Root

`C:\Users\paolo\WORKSPACCIO\10_PROJECTS\trading-bot\workflow\tasks\`

## Files Likely Involved

- `scripts/validate.py` — create this file
- `scripts/__init__.py` — create only if the directory requires it (not mandatory for a script)

## Implementation Note

Use this pattern for the script:

```python
"""Local validation script — runs all project quality gates."""
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
PYTHON = sys.executable

GATES: list[tuple[str, list[str]]] = [
    ("pytest",  [PYTHON, "-m", "pytest"]),
    ("ruff",    [PYTHON, "-m", "ruff", "check", "."]),
    ("mypy",    [PYTHON, "-m", "mypy", "bot/"]),
]

def main() -> int:
    failed: list[str] = []
    for name, cmd in GATES:
        print(f"\n{'=' * 60}")
        print(f"GATE: {name}")
        print("=" * 60)
        result = subprocess.run(cmd, cwd=PROJECT_ROOT)
        if result.returncode != 0:
            failed.append(name)

    print(f"\n{'=' * 60}")
    if failed:
        print(f"FAIL  gates failed: {', '.join(failed)}")
        return 1
    print("PASS  all gates passed")
    return 0

if __name__ == "__main__":
    sys.exit(main())
```

## Constraints

- Create `scripts/validate.py` only.
- Do not modify any file in `bot/`, `tests/`, or any config file.
- Do not modify workflow files (`workflow/tasks/`, `feature.md`, `pending.md`, `active.md`, `review-gate.md`, `done.md`).
- Do not touch `.env` or any secrets.
- Do not modify trading logic, strategies, risk management, or exchange behavior.
- Do not commit.
- Do not push.
- Do not start another task.
- Report every file changed.
- Report every command executed.

## Required Checks

After creating the file, run the validation script itself:

```
python scripts/validate.py
```

Report the full output. If any gate fails, report which gate and why — do not suppress failures.
If a tool is missing from the venv, report it explicitly instead of silently skipping.

## Final Output Required

Return compact output:

- summary
- files changed
- commands run
- test results (output of each gate)
- risks (if any)
- follow-up tasks (if any)
