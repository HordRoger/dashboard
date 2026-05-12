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
Next action: Create .github/workflows/ or equivalent. Decide runner.
Blocker: Deployment target not decided (Q6).

### T002 - Define deployment runbook

Memory Status: next-candidate
Owner: user
Source: feature.md OPEN_QUESTIONS Q6
Scope: Document how to run the bot in production (VPS, Docker, or other).
Next action: Decide deployment target, then write docs/deploy.md.
Blocker: Q6 unanswered.

### T003 - Define performance thresholds

Memory Status: next-candidate
Owner: user
Source: feature.md OPEN_QUESTIONS Q7, Q8
Scope: Set minimum Sharpe ratio and max drawdown targets for live trading readiness.
Next action: Define acceptance criteria and add to feature.md F009 and NON_FUNCTIONAL_REQUIREMENTS.
Blocker: Q7, Q8 unanswered.

## BLOCKED

No blocked task registered.

## PENDING

No additional pending tasks.

## DONE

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
