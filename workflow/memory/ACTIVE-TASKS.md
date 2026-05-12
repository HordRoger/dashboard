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

### T001 - Define CI/CD pipeline

Status: done
Owner: codex (executor); claude-code (orchestrator)
Source: feature.md (CONSTRAINTS, NON_FUNCTIONAL_REQUIREMENTS); D009; D011 Gate 4
Pending Queue ID: TASK-002
Scope: GitHub Actions workflow with parallel test/lint/type-check jobs feeding a
      docker-build job (push: false). Created .github/workflows/ci.yml, Dockerfile,
      .dockerignore. No registry push, no deploy, no live-trading enablement.
Review: REVIEW_PASSED — 21/21 checklist items — by feature-dev:code-reviewer at 2026-05-12.
Completed: 2026-05-12
Next action: None. Follow-ups (separate tasks): fix pre-existing 26 ruff + 17 mypy errors
            before declaring CI green; T002 deployment runbook (docs/deploy.md); future
            registry-push workflow (out of scope).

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
