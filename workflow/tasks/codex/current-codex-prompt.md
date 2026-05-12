# Codex Implementation Prompt

## Task ID

TASK-003

## Objective

Clear the pre-existing ruff (26) and mypy (17) errors so that `python scripts/validate.py`
exits 0 and the new CI workflow (from TASK-002) can reach green on its first run.

All fixes must be **conformance-only** -- no runtime behavior changes. pytest must remain
94/94 PASS. No string contents, function signatures, error messages, or logic flow may be
changed.

## Acceptance Criteria

- `python scripts/validate.py` exits 0 (all three gates green).
- pytest: 94/94 PASS, no regressions.
- `ruff check .`: 0 errors.
- `mypy bot/`: 0 errors.
- `bot/persistence/trade_logger.py`: the dead duplicate `log_order` definition at the top
  is removed; the active definition (the lower one, with try/except logging) is kept.
- `bot/persistence/trade_logger.py`: the `db_path` typing mismatch in `__init__` is
  resolved (e.g., `self.db_path: str | Path`), preserving the `:memory:` short-circuit
  behavior exactly.
- I001 unsorted-import errors are fixed via `ruff check . --fix`.
- E402 in `scripts/*.py` (imports after `sys.path.insert`) is silenced via per-line
  `# noqa: E402` -- this is the canonical pattern for sys.path-manipulation scripts.
- E501 line-too-long errors are reformatted with parentheses / line continuations. No
  string content may be changed.
- `requirements-dev.txt` gains `pandas-stubs>=2.2.0` and `types-PyYAML>=6.0.0`.
- A new `mypy.ini` is created with targeted `ignore_missing_imports = True` for `ccxt`,
  `ccxt.async_support`, and `pandas_ta` (no published stubs).
- No file outside the explicit allow-list is modified.
- No commit. No push.

## Source Feature

NON_FUNCTIONAL_REQUIREMENTS (Maintainability) -- follow-up flagged in TASK-002 REVIEW_PASSED.

## Source File

`C:\Users\paolo\WORKSPACCIO\10_PROJECTS\trading-bot\feature.md`
`C:\Users\paolo\WORKSPACCIO\10_PROJECTS\trading-bot\workflow\tasks\done.md` (TASK-002 entry)

## Architecture Context

- Python 3.12, ruff (target py312, line-length 100, select E/F/W/I), mypy (default config).
- `pytest.ini` enforces `testpaths=tests`, `asyncio_mode=strict`. Do not touch it.
- 94 tests currently pass in 3.17s. Any regression is a TASK-003 failure.
- Quality runner: `scripts/validate.py` (TASK-001). It runs pytest, ruff, mypy in order.
- New CI workflow (TASK-002) in `.github/workflows/ci.yml` runs the same three tools as
  parallel jobs; cleaning ruff/mypy will unblock first-run CI green.
- The project has no `mypy.ini`, `pyproject.toml`, or `setup.cfg`. Creating `mypy.ini` is
  the canonical place for mypy configuration.

## Existing Project Context — Verified Issues

### `bot/persistence/trade_logger.py` (4 mypy + 1 ruff = 5 errors)
- Line 117 has a duplicate `log_order` method that overrides the line-46 definition.
  Class-definition semantics: the second wins. The first is dead code.
- Lines 15--22: parameter `db_path: str = "trades.db"` is reassigned to `Path(...).resolve()`
  inside the function body, then `db_path.parent` is accessed. mypy reports:
  - L18 `assignment`: Path != str
  - L20, L21 `attr-defined`: "str" has no attribute "parent"
- Line 117 `no-redef` mirrors the ruff F811.

### `bot/core/portfolio.py` (1 ruff)
- L86: error message line is 102 chars (limit 100). Reformat by breaking the f-string.

### `bot/strategies/ensemble.py` (1 ruff)
- L17: error message line is 122 chars. Reformat by breaking the f-string.

### `scripts/*.py` (multiple ruff)
- I001 unsorted imports -- run `ruff check . --fix`.
- E402 module-level imports after `sys.path.insert(...)` -- add `# noqa: E402` per line.
- E501 if any -- reformat.

### Pandas / yaml / ccxt mypy (~10 errors)
- pandas/yaml: stubs exist -- add `pandas-stubs` and `types-PyYAML` to `requirements-dev.txt`.
- ccxt: no published stubs -- add `[mypy-ccxt]` and `[mypy-ccxt.async_support]` with
  `ignore_missing_imports = True` in `mypy.ini`.
- pandas_ta: include defensively (`[mypy-pandas_ta]` with `ignore_missing_imports = True`).

## Code Project Root

`C:\Users\paolo\WORKSPACCIO\10_PROJECTS\trading-bot\`

## Workflow Root

`C:\Users\paolo\WORKSPACCIO\10_PROJECTS\trading-bot\workflow\tasks\`

## Files You MAY Modify (allow-list)

Source files (existing):
- `bot/persistence/trade_logger.py`
- `bot/core/portfolio.py`
- `bot/strategies/ensemble.py`
- `main.py` (only if it has ruff/mypy errors; verify first via ruff/mypy output)
- `scripts/backtest.py`
- `scripts/backtest_run.py`
- `scripts/download_history.py`
- `scripts/optimize_ma.py`

Config files:
- `requirements-dev.txt` (add `pandas-stubs>=2.2.0`, `types-PyYAML>=6.0.0`)

New files:
- `mypy.ini` (create with the configuration described above)

You MUST run `ruff check .` and `mypy bot/` FIRST and let the actual output drive
which files you touch. Do not modify a file that no longer has an error.

## Files You MUST NOT Modify

- `tests/` (any file)
- `bot/` (except the three files in the allow-list above)
- `pytest.ini`, `ruff.toml`, `requirements.txt`, `config.yaml`
- `.env`, `.env.example`, `.gitignore`, `.gitattributes`
- `.github/workflows/ci.yml`, `Dockerfile`, `.dockerignore` (TASK-002 artifacts)
- `feature.md`, `CLAUDE.md`, `docs/` (any file)
- Anything under `workflow/`
- Anything under `.claude/`

## Implementation Guidance

### `bot/persistence/trade_logger.py`

**Fix 1: Remove the dead duplicate.** Delete the FIRST `log_order` definition (lines 46--95
inclusive). Keep the SECOND one (the lower one with try/except logging). After the delete,
the file should have exactly one `log_order` method.

Verify by running `pytest tests/` -- any test that exercises `log_order` should still pass
because tests have been hitting the SECOND definition (the active one) all along.

**Fix 2: db_path typing.** Refactor `__init__` to use a `str | Path` union. Recommended:

```python
def __init__(self, db_path: str = "trades.db") -> None:
    self.db_path: str | Path
    if db_path == ":memory:":
        self.db_path = db_path
    else:
        resolved = Path(db_path).resolve()
        if not os_path.exists(resolved.parent):
            raise ValueError(
                f"Database parent directory does not exist: {resolved.parent}"
            )
        self.db_path = resolved
    self._connection: aiosqlite.Connection | None = None
```

Behavior preservation check:
- `TradeLogger(":memory:")` -> `self.db_path == ":memory:"` (str). Same as before.
- `TradeLogger("trades.db")` -> `self.db_path` is a resolved `Path`. Same as before.
- Same ValueError raised with same message when parent directory is missing.

### `bot/core/portfolio.py` L86 E501

Reformat by wrapping the f-string in parentheses across two lines. Do NOT change the
message content.

### `bot/strategies/ensemble.py` L17 E501

Same: wrap the f-string. Do NOT change the message content.

### `scripts/*.py` I001 + E402 + E501

1. Run `ruff check scripts/ --fix` to auto-fix I001.
2. For each E402 line in a script that follows `sys.path.insert(...)`, append
   `  # noqa: E402` to the import line. Do not move imports.
3. For any remaining E501, reformat using parentheses/continuations.

### `requirements-dev.txt`

Append:
```
pandas-stubs>=2.2.0
types-PyYAML>=6.0.0
```

Then install them in the venv before re-running mypy:
```
.venv/Scripts/python.exe -m pip install pandas-stubs>=2.2.0 types-PyYAML>=6.0.0
```

### `mypy.ini` (new file)

```ini
[mypy]
python_version = 3.12

[mypy-ccxt]
ignore_missing_imports = True

[mypy-ccxt.async_support]
ignore_missing_imports = True

[mypy-pandas_ta]
ignore_missing_imports = True
```

## Constraints

- Work only on this task.
- Modify only files in the allow-list above.
- Do not change runtime behavior anywhere.
- Do not change test files.
- Do not change error message text.
- Do not introduce new runtime dependencies.
- Do not commit. Do not push.
- Report every changed file.
- Report every command executed.
- Report before/after error counts for ruff AND mypy.

## Required Checks

1. **Before any fixes:** run `ruff check .` and `mypy bot/` and capture the exact baseline
   (error count per tool). This is the "before" snapshot.
2. **After all fixes:**
   a. Run `pytest` -- must be 94/94 PASS. If anything fails, stop and report.
   b. Run `ruff check .` -- must be 0 errors. If any remain, stop and report which.
   c. Run `mypy bot/` -- must be 0 errors. If any remain, stop and report which.
   d. Run `python scripts/validate.py` -- must exit 0.
3. **Verify diff scope:** `git status --short` should show only files from the allow-list
   (plus the new `mypy.ini`). If any other path appears, stop and report.

## Final Output Required

Return compact output to `workflow/tasks/codex/codex-output.md`:

- summary
- files changed (every one, with one-line description)
- commands run (every one, with exit code)
- test results: BEFORE/AFTER counts for pytest, ruff, mypy; final validate.py exit code
- risks (any latent behavioral concerns, especially around the trade_logger refactor)
- follow-up tasks (if any)
- compliance confirmation (allow-list discipline, no commit, no push)
