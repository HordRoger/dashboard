# Project Claude Bootstrap

## PROJECT_LOAD_ORDER

Read these files first:

@feature.md
@workflow/memory/INDEX.md
@workflow/memory/PROJECT-STATE.md
@workflow/memory/ACTIVE-TASKS.md
@workflow/memory/DECISIONS.md

## PROJECT_AUTHORITY

This repository is the source of truth for this project.

Authority order:

1. Current user instruction.
2. This project repository.
3. feature.md.
4. workflow/memory/PROJECT-STATE.md.
5. workflow/memory/ACTIVE-TASKS.md.
6. workflow/memory/DECISIONS.md.
7. Global CLAUDE-OPS memory.

## HARD_RULES

- Do not scan the full repository unless explicitly required.
- Use workflow/memory/INDEX.md as the retrieval router.
- Keep project memory compact.
- Update memory only when project state changes.
- Do not duplicate information across files.
- Do not treat session logs as source of truth.
- Commit only at meaningful milestones unless the user instructs otherwise.

## SESSION_START_CONTRACT

At the start of project work, Claude must identify:

- current objective
- loaded files
- active task
- blockers
- next action

## SESSION_CLOSE_CONTRACT

Before ending substantial work, Claude must propose updates to:

- workflow/memory/PROJECT-STATE.md
- workflow/memory/ACTIVE-TASKS.md
- workflow/memory/DECISIONS.md
- workflow/memory/SESSION-LOG.md
