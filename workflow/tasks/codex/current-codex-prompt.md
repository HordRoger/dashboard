# Codex Implementation Prompt

## Task ID

TASK-004 (implements feature-level T004 from ACTIVE-TASKS.md)

## Objective

Properly type-narrow the two source sites that `pandas-stubs` surfaced after TASK-003, then
remove the two temporary per-module `disable_error_code` sections from `mypy.ini`.

All fixes must be **conformance-only** -- no runtime behavior change, no error-message change,
no public API change. pytest must remain 94/94 PASS.

## Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest 94/94 PASS (no regressions).
- `ruff check .` reports 0 errors.
- `mypy bot/` reports 0 errors WITHOUT the two `disable_error_code` sections.
- `bot/core/backtester.py:37` is fixed properly using `typing.cast(int, index)` (or an
  equivalent behavior-preserving narrowing like the enumerate pattern -- see Implementation
  Guidance). No `# type: ignore`. No `disable_error_code`.
- `bot/strategies/llm_signal.py:240-241` is fixed properly with an explicit `None`-guard
  before `pd.to_numeric`. No `# type: ignore`. No `disable_error_code`.
- `mypy.ini` no longer contains the `[mypy-bot.core.backtester]` or
  `[mypy-bot.strategies.llm_signal]` sections, and the explanatory comment block above
  them is also removed.
- The other `mypy.ini` sections (`[mypy]`, `[mypy-ccxt]`, `[mypy-ccxt.async_support]`,
  `[mypy-pandas_ta]`) are preserved unchanged.
- No file outside the allow-list is modified.

## Source Feature

T004 (ACTIVE-TASKS.md NEXT) -- TASK-003 REVIEW_PASSED follow-up.

## Source File

`C:\Users\paolo\WORKSPACCIO\10_PROJECTS\trading-bot\workflow\memory\ACTIVE-TASKS.md`
`C:\Users\paolo\WORKSPACCIO\10_PROJECTS\trading-bot\workflow\tasks\done.md` (TASK-003 entry)

## Architecture Context

- The two errors were introduced when TASK-003 added `pandas-stubs>=2.2.0` to
  `requirements-dev.txt` to give mypy stub coverage for pandas. The stubs are correct;
  the project code is the imprecise side and now needs explicit narrowing.

### `bot/core/backtester.py:37`

Current code (lines 36-37):

```python
for index, candle in candle_frame.iterrows():
    rolling_frame = candle_frame.iloc[: index + 1].copy()
```

`DataFrame.iterrows()` yields `(index: Hashable, row: Series)` per pandas-stubs. At runtime,
`candle_frame` is built from `candles_to_dataframe(list[dict])` which produces a default
`RangeIndex` (integers 0, 1, 2, ...), so `index` IS an `int` at runtime. mypy cannot know
this because `Hashable` is the static type.

The `mypy.ini` currently suppresses this with `disable_error_code = operator`. T004 removes
that suppression and narrows the type at the call site.

### `bot/strategies/llm_signal.py:240-241`

Current code (lines 239-243):

```python
last = df.iloc[-1]
open_price = pd.to_numeric(last.get("open"), errors="coerce")
close_price = pd.to_numeric(last.get("close"), errors="coerce")
if pd.isna(open_price) or pd.isna(close_price) or float(open_price) == 0.0:
    return 0.0
```

`last.get("open")` returns `Any | None` per pandas-stubs. `pd.to_numeric` does not have a
public overload that accepts `None`, hence `call-overload`. At runtime, `pd.to_numeric(None,
errors="coerce")` returns `NaN` -- but the static stubs disallow it.

The `mypy.ini` currently suppresses this with `disable_error_code = call-overload`. T004
removes that suppression and adds an explicit `None`-guard.

## Existing Project Context

Current `mypy.ini` content (verified at task-claim time):

```ini
[mypy]
python_version = 3.12

[mypy-ccxt]
ignore_missing_imports = True

[mypy-ccxt.async_support]
ignore_missing_imports = True

[mypy-pandas_ta]
ignore_missing_imports = True

# Per-module disables for errors surfaced only after adding pandas-stubs.
# These files are out of scope for TASK-003 (conformance-only, no runtime changes).
# A proper fix requires touching the source, which is reserved for a follow-up task.
[mypy-bot.core.backtester]
disable_error_code = operator

[mypy-bot.strategies.llm_signal]
disable_error_code = call-overload
```

After T004, the file must contain only the first 4 sections (no comment block, no
`bot.core.backtester` or `bot.strategies.llm_signal` sections).

## Code Project Root

`C:\Users\paolo\WORKSPACCIO\10_PROJECTS\trading-bot\`

## Files You MAY Modify (allow-list)

- `bot/core/backtester.py`
- `bot/strategies/llm_signal.py`
- `mypy.ini`

## Files You MUST NOT Modify

- `tests/` (any file)
- Any `bot/` file other than the two listed above.
- `feature.md`, `CLAUDE.md`, `pytest.ini`, `ruff.toml`, `requirements.txt`,
  `requirements-dev.txt`, `config.yaml`, `.env*`, `.gitignore`, `.gitattributes`,
  `.github/`, `Dockerfile`, `.dockerignore`.
- Anything under `workflow/`, `docs/`, or `.claude/`.

## Implementation Guidance

### Fix 1: `bot/core/backtester.py:37`

Two equivalent options (pick the cleaner; do NOT do both):

**Option A (recommended -- minimal diff, explicit narrowing):**

```python
from typing import Any, cast  # extend the existing typing import

# ... later, at the loop ...
for index, candle in candle_frame.iterrows():
    rolling_frame = candle_frame.iloc[: cast(int, index) + 1].copy()
```

`typing.cast` is a no-op at runtime; behavior is preserved exactly. mypy now treats `index`
as `int` at that specific use site.

**Option B (slightly larger diff, no cast needed):**

```python
for i, (_, candle) in enumerate(candle_frame.iterrows()):
    rolling_frame = candle_frame.iloc[: i + 1].copy()
```

`enumerate` provides a typed `int` counter; the original `index` value is discarded with `_`.
At runtime the result is identical because the dataframe's default RangeIndex matches the
enumerate counter.

If you pick Option A, verify that `from typing import` already includes the symbols you need
and extend rather than duplicate. If you pick Option B, verify that nothing inside the loop
body references `index` directly.

### Fix 2: `bot/strategies/llm_signal.py:240-241`

Add explicit `None`-guard before `pd.to_numeric`. Use `float("nan")` as the fallback so the
existing `pd.isna(...)` check in the next line continues to early-return 0.0 for missing
data:

```python
last = df.iloc[-1]
raw_open = last.get("open")
raw_close = last.get("close")
open_price = pd.to_numeric(
    raw_open if raw_open is not None else float("nan"),
    errors="coerce",
)
close_price = pd.to_numeric(
    raw_close if raw_close is not None else float("nan"),
    errors="coerce",
)
if pd.isna(open_price) or pd.isna(close_price) or float(open_price) == 0.0:
    return 0.0
```

Behavior preservation check:
- key missing -> `None` -> fallback `nan` -> `pd.to_numeric(nan, "coerce")` is `nan` -> `pd.isna` True -> return 0.0 (same as before).
- key present, value is `None` -> same path as above.
- key present, value is 0 -> `pd.to_numeric(0, "coerce")` is 0 -> `float == 0.0` True -> return 0.0 (same as before).
- key present, value is valid number -> normal computation (same as before).

Note: do NOT use `or` short-circuit (`last.get("open") or float("nan")`) because Python
treats `0` as falsy and that would substitute `nan` for a valid `0` value, changing behavior.

### Fix 3: `mypy.ini`

Remove the entire trailing block from `# Per-module disables for errors surfaced only after
adding pandas-stubs.` through the last line. The resulting file should end with the
`[mypy-pandas_ta]` section:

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

(Single trailing newline at EOF.)

## Constraints

- Modify only the three allow-list files.
- No runtime behavior change. No error-message change.
- No `# type: ignore`. No new `disable_error_code`.
- No changes to test files. No commits. No pushes.
- Report every changed file. Report every command run.

## Required Checks (in order)

1. Baseline capture: `.venv/Scripts/python.exe -m ruff check .` and `.venv/Scripts/python.exe
   -m mypy bot/`. With current `mypy.ini`, mypy should report 0 errors (suppressions are
   in effect). Capture both outputs.
2. Apply the three fixes.
3. Re-run `.venv/Scripts/python.exe -m mypy bot/` -- must report 0 errors WITHOUT the two
   suppression sections (which you have just removed).
4. Re-run `.venv/Scripts/python.exe -m ruff check .` -- must report 0 errors.
5. Run `.venv/Scripts/python.exe -m pytest` -- must report 94 passed.
6. Run `.venv/Scripts/python.exe scripts/validate.py` -- must exit 0.
7. Run `git status --short` -- must show only the three allow-list paths plus the
   orchestrator's workflow state edits.

If ANY check fails, do NOT mask it -- stop and report.

## Final Output Required

Return compact output to `workflow/tasks/codex/codex-output.md`:

- summary
- files changed (every one, with one-line description)
- commands run (every one, with exit code)
- test results: BEFORE/AFTER for pytest, ruff, mypy; final validate.py exit code
- risks (any latent behavioral concerns -- especially around the iterrows fix and the
  None-guard fix)
- follow-up tasks (if any)
- compliance confirmation (allow-list discipline, no behavior change, no commit, no push)
