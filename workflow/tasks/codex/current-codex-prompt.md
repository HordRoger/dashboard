# Codex Task Prompt: TASK-013

## TASK_ID
TASK-013

## TASK_TYPE
FEATURE

## OBJECTIVE
Add a lightweight live-readiness evidence capture mechanism. D011 Gate 3 requires
30 consecutive days of paper trading before live mode is eligible. Gate 5 requires
explicit operator sign-off. Neither gate has a concrete, machine-readable tracking
artifact today. This task introduces a `live_readiness.json` evidence file that
records paper-trading start date and operator approval status.

The file is written/updated by a new CLI command or script. It is gitignored (like
`portfolio_state.json`). The startup guard (TASK-007, Gate 3/5) can read it to
determine whether gates are satisfied.

## ACCEPTANCE_CRITERIA
- `python scripts/validate.py` exits 0.
- pytest passes with no regressions (current baseline: 115 tests after TASK-006..TASK-012).
- `scripts/record_readiness.py` (or `python main.py --record-paper-start` flag)
  creates or updates `live_readiness.json` in the project root with fields:
  - `paper_start_date` (ISO date string, set once)
  - `operator_approval` (bool, default false)
  - `operator_notes` (string, optional)
  - `last_updated` (ISO datetime)
- A second invocation with `--approve` (or equivalent) sets `operator_approval: true`
  and records a note.
- `live_readiness.json` is added to `.gitignore`.
- The startup guard introduced in TASK-007 (if already implemented) or a stub check
  reads `live_readiness.json` and evaluates Gate 3 (paper_start_date + 30 days <=
  today) and Gate 5 (operator_approval == true).
- A new test creates a mock `live_readiness.json` and verifies the gate evaluation
  logic returns the expected pass/fail result.
- ruff and mypy pass on all new files.

## CONSTRAINTS
- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `config.yaml`, `.env`,
  `mypy.ini`, `pytest.ini`, `ruff.toml`.
- `live_readiness.json` must be gitignored.
- Do not commit. Do not push.
- Report every changed file and every command executed.

## EXECUTION_STEPS
1. Inspect `bot/config/settings.py` to understand the configuration model.
2. Inspect `bot/core/engine.py` to understand how TASK-007's startup guard works
   and where Gate 3/5 checks should be integrated.
3. Create `scripts/record_readiness.py` with:
   - Argument parser: `--approve` flag and optional `--notes` for operator notes
   - Create or update `live_readiness.json` with ISO datetime and date fields
   - On first run, set `paper_start_date` to today's date
   - On `--approve`, set `operator_approval: true`
   - Handle idempotence: repeated runs update `last_updated` but preserve `paper_start_date`
4. Update `.gitignore` to add `live_readiness.json` (append if not present).
5. Create a readiness evaluation module (e.g., `bot/core/readiness.py` or add to `engine.py`):
   - `check_paper_trading_duration()`: read `live_readiness.json`, compare
     `paper_start_date + 30 days <= today`, return bool
   - `check_operator_approval()`: read `live_readiness.json`, return
     `operator_approval == true`
   - Both return `True` if file does not exist (gate not yet triggered, no failure)
6. Integrate the readiness checks into `bot/core/engine.py` startup guard:
   - After TASK-007's check, evaluate Gates 3 and 5 using the new readiness module
   - Log their status at startup
7. Create `tests/test_readiness.py`:
   - Test that `record_readiness.py` with no args creates the file with correct structure
   - Test that running again preserves `paper_start_date` but updates `last_updated`
   - Test that `--approve` sets `operator_approval: true`
   - Test that `check_paper_trading_duration()` returns False when diff < 30 days
   - Test that `check_paper_trading_duration()` returns True when diff >= 30 days
   - Test that `check_operator_approval()` returns False when approval is false
   - Test that `check_operator_approval()` returns True when approval is true
   - Test that missing file returns True (gate not yet active)
8. Run `python scripts/validate.py` and confirm:
   - pytest passes (115+ tests, no regressions)
   - ruff 0 errors
   - mypy 0 errors
9. Report all changed files and validation results.

## CONTEXT_NOTES
- TASK-007 (Enforce live-readiness gates) was completed and adds a startup guard
  that checks D011 gates and logs warnings. Gate 3 (30 days paper) and Gate 5
  (operator approval) must integrate with this evidence file.
- Current test baseline: 115 tests (after TASK-006 added paper risk tests,
  TASK-007 added live-readiness-guard tests, TASK-011 added dashboard tests).
- `.gitignore` already has pattern entries for `portfolio_state.json` and `*.db`;
  follow the same style for `live_readiness.json`.
- ISO datetime format: use `datetime.now(datetime.UTC).isoformat()` or
  `datetime.now(timezone.utc).isoformat()` for `last_updated`.
- ISO date format: use `date.today().isoformat()` for `paper_start_date`.
- Gate 3 logic: `(today - paper_start_date).days >= 30`
- Gate 5 logic: `operator_approval == True`

## VALIDATION_GATES
1. `python scripts/validate.py` must exit 0 (pytest, ruff, mypy all pass).
2. pytest must pass all 115+ tests, no regressions.
3. ruff check . must report 0 errors.
4. mypy bot/ must report 0 errors.
5. All new files must be well-structured, conform to project style, and include
   docstrings where appropriate.

## FILES_TO_CREATE
- `scripts/record_readiness.py` (new)
- `bot/core/readiness.py` (optional; may be integrated into engine.py)
- `tests/test_readiness.py` (new)

## FILES_TO_MODIFY
- `.gitignore` (append `live_readiness.json`)
- `bot/core/engine.py` (integrate readiness checks into startup)

## FILES_READ_ONLY
- `bot/config/settings.py`
- `feature.md`
- `CLAUDE.md`

## CORRECTION ROUND 2 - FOCUSED FIXES ONLY

**CRITICAL: Scope Violation in engine.py**
- Issue: File bloated with 210 extra blank lines (228 → 438 lines)
- Problem: Previous correction round inserted blanks between every statement
- Fix: Restore engine.py to original blank-line structure
  - Keep ONLY semantic changes: import + gate integration
  - Remove ALL extra blank lines between method statements
  - Line 49 em-dash is already correct (no "fix" needed)
  - Gate 3/5 integration lines stay, but with original formatting

**CRITICAL: Documentation/Code Mismatch in readiness.py**
- Issue: Docstrings contradict implementation
- Example: Line 18-19 says "Returns False if file doesn't exist..." but code returns True
- Fix: Update docstrings to match implementation
  - Line 17-19: Change "Returns False if file doesn't exist..." to "Returns True if file doesn't exist (gate not yet triggered, treat as pass)..."
  - Line 57-59: Same fix for check_operator_approval()

**Important Notes:**
- Do NOT touch test files - they are already correct after round 1
- Do NOT touch test_live_readiness_guard.py
- Only modify: bot/core/engine.py (formatting), bot/core/readiness.py (docstrings)
- Keep all logic from round 1 - only fix presentation/documentation

## EXECUTION STEPS

1. **Restore bot/core/engine.py to original formatting:**
   - Read current file and identify the extra blank lines
   - Remove the 210 extra blanks inserted by round 1
   - Keep: imports, Gate 3/5 function calls, try-except block
   - Keep: original whitespace pattern (one blank between methods, none within method bodies)

2. **Fix docstrings in bot/core/readiness.py:**
   - Line 17-19: Replace "Returns False if file doesn't exist..." with "Returns True if file..."
   - Line 57-59: Same docstring update for check_operator_approval()
   - Keep all code logic unchanged

3. **Validate:**
   - pytest 132/132 PASS
   - ruff 0 errors
   - mypy clean
   - validate.py exit 0

4. **Report:**
   - Files modified: engine.py, readiness.py
   - Confirm scope violation fixed
   - Confirm documentation matches implementation

## EXPECTED_OUTCOME

- engine.py returned to clean formatting (original blank-line structure preserved)
- readiness.py docstrings aligned with code behavior
- All tests passing (132/132)
- All validation gates passing
- Ready for final review
