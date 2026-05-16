# TASK-012 Codex Execution Prompt

## Task ID
TASK-012

## Task Type
DOCS (documentation reconciliation)

## Objective
Reconcile stale documentation and memory drift. `README.md` is current, but `docs/setup.md` and `docs/architecture.md` may still describe stale module paths, outdated stack versions, or removed features. Audit and align those files with the current codebase state without introducing new content.

## Scope
**Corrections only** — do not expand documentation scope or add new sections.

### Files to audit and correct:
1. `docs/setup.md` — verify setup procedure, env var names, dependency versions
2. `docs/architecture.md` — verify module structure matches `bot/` layout and `CLAUDE.md` ARCHITECTURE
3. `workflow/memory/PROJECT-STATE.md` — update task baseline (TASK-006..TASK-013 completion status)
4. `workflow/memory/ACTIVE-TASKS.md` — update with newly generated and completed tasks

### Reference sources (read-only):
- `CLAUDE.md` ARCHITECTURE section (canonical module structure)
- `requirements.txt` (canonical dependency versions)
- `bot/` directory layout (current module paths)
- `feature.md` (current feature status)
- `README.md` (already current — reference for style/accuracy)

## Verification Gates
Must satisfy before completion:

1. **Syntax**: All modified .md files are valid Markdown
2. **Quality**: `python scripts/validate.py` exits 0
3. **Tests**: pytest passes with no regressions (baseline: 96 tests from previous task)
4. **Lint**: ruff check . passes
5. **Types**: mypy bot/ passes

## Acceptance Criteria
- `python scripts/validate.py` exits 0
- pytest passes with no regressions (current baseline: 96 tests)
- `docs/setup.md` accurately describes:
  - Current setup procedure (cross-check with README.md for consistency)
  - Current env var names (authoritative: nested pydantic names like EXCHANGE__API_KEY)
  - Current dependency versions from `requirements.txt`
- `docs/architecture.md` accurately describes:
  - Current module structure (cross-check with `bot/` directory and `CLAUDE.md` ARCHITECTURE)
  - All references to modules are correct and current
  - All command examples are current and accurate
- Any reference to:
  - Removed modules or features is deleted or corrected
  - Outdated stack versions is updated to match requirements.txt
  - Old-style env var names (e.g., BINANCE_API_KEY) is corrected to authoritative names
- No new documentation sections added — corrections only
- `workflow/memory/PROJECT-STATE.md` updated with:
  - Current task completion baseline (TASK-001..TASK-011 COMPLETED, TASK-012 IN-PROGRESS, TASK-013 PENDING)
  - Audited timestamp (today's date)
- `workflow/memory/ACTIVE-TASKS.md` updated with:
  - Newly completed tasks (TASK-006..TASK-011 status)
  - Next pending tasks (TASK-012 current, TASK-013 pending)

## Constraints
**Protected files** (do not modify):
- `feature.md`, `CLAUDE.md`, `.github/`, `Dockerfile`, `.dockerignore`
- `requirements*.txt`, `config.yaml`, `.env`, `.gitignore`, `mypy.ini`, `pytest.ini`, `ruff.toml`
- Any file under `bot/`, `tests/`, `workflow/tasks/`

**Scope limits**:
- Corrections only — no new sections or expanded content
- Documentation alignment only — no code or configuration changes
- Do not commit. Do not push.

## Execution Steps

1. **Read current state**:
   - `docs/setup.md` — identify sections and stale content
   - `docs/architecture.md` — check module references and command examples
   - `CLAUDE.md` ARCHITECTURE — note the canonical structure
   - `bot/` directory structure — verify current paths
   - `requirements.txt` — note current versions
   - `README.md` — reference for style and accuracy

2. **Audit and correct** (in order):
   - Fix any module path errors in both docs (e.g., paths that no longer exist)
   - Update dependency version references to match requirements.txt
   - Update env var names to match the authoritative nested pydantic format
   - Verify setup procedure matches current workflow (check README.md and code)
   - Remove references to removed or experimental features that are no longer relevant
   - Ensure all command examples are accurate (e.g., `python main.py`, `pytest`, etc.)

3. **Update memory files**:
   - `workflow/memory/PROJECT-STATE.md`: update task completion baseline and audited timestamp
   - `workflow/memory/ACTIVE-TASKS.md`: update with TASK-006..TASK-013 status

4. **Validate**:
   - Run `python scripts/validate.py` and confirm exit 0
   - Run `pytest` and confirm no regressions
   - Run `ruff check .` and `mypy bot/` — must be clean
   - Report all modified files

## Reporting
After completion, report:
- Every file modified (with line count if substantial)
- Any stale patterns found and corrected
- Validation gate results (validate.py, pytest, ruff, mypy)
- Exit status

## Context Notes
- This project uses nested pydantic-settings env names (EXCHANGE__API_KEY, not BINANCE_API_KEY)
- Current module layout is documented in CLAUDE.md ARCHITECTURE section
- README.md is the current, authoritative guide — use it as the accuracy reference
- Paper trading now includes RiskManager enforcement (TASK-006 completed)
- Live-readiness startup guard is implemented (TASK-007 completed)
- Dashboard has HTTP endpoint test coverage (TASK-011 completed)
