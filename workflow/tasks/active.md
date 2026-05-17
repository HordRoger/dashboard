## TASK-ID: TASK-013

State: REVIEW_PASSED
Priority: MEDIUM
Type: FEATURE
Owner: codex
Source Feature: T014 -- feature.md F002, NON_FUNCTIONAL_REQUIREMENTS
Source File: feature.md
Created At: 2026-05-16
Claimed At: 2026-05-17
Codex Started At: 2026-05-17
Codex Completed At: 2026-05-17
Review Started At: 2026-05-17
Review Completed At: 2026-05-17
Correction Round 1 Started At: 2026-05-17
Correction Round 1 Completed At: 2026-05-17
Review Round 2 Started At: 2026-05-17
Review Round 2 Completed At: 2026-05-17
Correction Round 2 Started At: 2026-05-17

### Objective

Add a lightweight live-readiness evidence capture mechanism. D011 Gate 3 requires
30 consecutive days of paper trading before live mode is eligible. Gate 5 requires
explicit operator sign-off. Neither gate has a concrete, machine-readable tracking
artifact today. This task introduces a `live_readiness.json` evidence file that
records paper-trading start date and operator approval status.

### Objective (detailed)

The file is written/updated by a new CLI command or script. It is gitignored (like
`portfolio_state.json`). The startup guard (TASK-007, Gate 3/5) can read it to
determine whether gates are satisfied.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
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

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `config.yaml`, `.env`,
  `mypy.ini`, `pytest.ini`, `ruff.toml`.
- `live_readiness.json` must be gitignored.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `scripts/record_readiness.py` -- new file (or extend `main.py` with a flag)
- `.gitignore` -- add `live_readiness.json`
- `bot/core/engine.py` -- read `live_readiness.json` in startup guard (if TASK-007 done)
- `tests/` -- new test for gate evaluation logic

### Lifecycle Log

- Generated from feature.md T014 by architect (IDLE) at 2026-05-16.
- Transitioned to CLAIMED at 2026-05-17 by start-work skill chained execution.
