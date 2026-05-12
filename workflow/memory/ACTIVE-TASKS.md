# Active Tasks

## SECTION_SEMANTICS

- NOW: task currently in active execution (one at a time).
- NEXT: memory-level next-candidate summary. Operator shortlist, not an execution queue.
- BLOCKED: tasks that cannot proceed without a missing input or decision.
- PENDING: additional memory-level pending notes, if any. Not the authoritative queue.
- Authoritative executable queue: workflow/tasks/pending.md.
- This file (ACTIVE-TASKS.md) is memory summary only, not the execution queue.

## NOW

No active task registered.

## NEXT

### T001 - Define CI/CD pipeline

Memory Status: next-candidate
Owner: user
Source: feature.md (CONSTRAINTS, NON_FUNCTIONAL_REQUIREMENTS)
Scope: Select CI runner (GitHub Actions or equivalent). Define test, lint, type-check pipeline.
      Pipeline must produce a Docker image as primary artifact (D009).
Next action: Create .github/workflows/ or equivalent. Decide CI runner.
Blocker: none

### T002 - Define deployment runbook

Memory Status: next-candidate
Owner: user
Source: feature.md OPEN_QUESTIONS Q6
Scope: Document how to run the bot on an Ubuntu VPS using Docker or Docker Compose (D009).
      Target: docs/deploy.md.
Next action: Write docs/deploy.md covering VPS setup, Docker Compose config, env var
             injection, and live mode opt-in procedure.
Blocker: none

## BLOCKED

No blocked task registered.

## PENDING

No additional pending tasks.

## DONE

### T003 - Define performance thresholds

Status: done
Owner: user
Source: feature.md OPEN_QUESTIONS Q7, Q8
Scope: Sharpe >= 1.0 annualized net (D010). Full live readiness policy defined as 5-gate
       checklist: backtest, paper trading, risk, operations, manual approval (D011).
Completed: 2026-05-12
Next action: None.

### T000 - Documentation and memory migration

Status: done
Owner: claude
Source: migration plan (2026-05-10)
Scope: Populate feature.md, PROJECT-STATE.md, ACTIVE-TASKS.md, DECISIONS.md,
       PROJECT-LEXICON.md, INDEX.md, docs/architecture.md, docs/setup.md from source code.
       Added portfolio_state.json to .gitignore (Q5 gap).
Next action: None.

## TASK_FORMAT

### T000 - Task title

Status: active | blocked | done
Memory Status: next-candidate  (NEXT section only -- not an execution status)
Owner: claude | user | codex | other
Source: feature.md | user | decision | bug
Scope: short description
Next action: exact next action
Blocker: blocker if any

## LINKS

- [[workflow/memory/PROJECT-STATE.md|Project State]]
- [[feature.md|Project Specification]]
- [[docs/setup.md|Setup Guide]]
