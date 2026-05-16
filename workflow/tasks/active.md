## TASK-ID: TASK-012

State: REVIEW_PASSED
Priority: MEDIUM
Type: DOCS
Owner: codex
Source Feature: T013 -- feature.md IMPLEMENTATION_AUDIT, Documentation
Source File: feature.md
Created At: 2026-05-16
Claimed At: 2026-05-17

### Objective

Reconcile stale documentation and memory drift. `README.md` is current, but
`docs/setup.md` and `docs/architecture.md` may still describe stale module paths,
outdated stack versions, or removed features. This task audits and aligns those files
with the current codebase state without introducing new content.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- `docs/setup.md` accurately describes the current setup procedure, current env var
  names, and current dependency versions (cross-check with `requirements.txt`).
- `docs/architecture.md` accurately describes the current module structure
  (cross-check with `bot/` directory layout and `CLAUDE.md` ARCHITECTURE section).
- Any reference to modules, commands, or configuration keys that no longer exist
  is removed or corrected.
- No new documentation sections are added; scope is corrections only.
- `workflow/memory/PROJECT-STATE.md` and `workflow/memory/ACTIVE-TASKS.md` are
  updated to reflect the current task baseline (TASK-006..TASK-013 now pending).

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `.github/`, `Dockerfile`, `.dockerignore`,
  `requirements*.txt`, `config.yaml`, `.env`, `.gitignore`, `mypy.ini`, `pytest.ini`,
  `ruff.toml`, or any file under `bot/` or `tests/`.
- Scope is corrections only -- do not expand documentation scope.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `docs/setup.md` -- align with current env vars, commands, versions
- `docs/architecture.md` -- align with current module layout
- `workflow/memory/PROJECT-STATE.md` -- update task baseline
- `workflow/memory/ACTIVE-TASKS.md` -- update with newly generated tasks
