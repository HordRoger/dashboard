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

### T013 - Add live-readiness evidence capture

Memory Status: next-candidate
Owner: codex
Source: feature.md T014
Scope: Create scripts/record_readiness.py to track paper-start date and operator approval.
      live_readiness.json (gitignored) feeds the D011 Gate 3/5 checks.
      Parser in TradingEngine startup reads the file.

## BLOCKED

No blocked task registered.

## PENDING

No additional pending tasks.

## DONE

### TASK-012 - Documentation Reconciliation

Status: done
Owner: codex (executor); claude-code (orchestrator)
Source: feature.md IMPLEMENTATION_AUDIT, Documentation
Scope: Audited docs/setup.md and docs/architecture.md against current codebase state.
      Found and corrected stale command flags: download_history.py --start -> --since,
      backtest.py missing --csv argument. Added BacktestResult to architecture.md module map.
Review: REVIEW_COMPLETED -- all gates passing (115 tests, ruff 0, mypy 0).
       docs/setup.md and docs/architecture.md corrected. Memory updated.
Completed: 2026-05-17
Next action: None. Documentation now aligned with current state.

### T002 - Define deployment runbook

Status: done
Owner: codex (executor); claude-code (orchestrator)
Source: feature.md OPEN_QUESTIONS Q6; D009; D011 Gate 4
Pending Queue ID: TASK-005
Scope: Created docs/deploy.md (147 lines) -- full deployment and operations runbook:
      prerequisites, clone/configure, env vars table, docker-compose.yml example,
      start/stop/update/rollback, logging, emergency shutdown, live mode opt-in (9-step,
      all D011 gates, explicit operator approval required).
Review: REVIEW_PASSED -- 14/14 checklist items -- by claude-code orchestrator at 2026-05-16.
       D011 Gate 4 (Operations) satisfied.
Completed: 2026-05-16
Next action: None. T002 fully resolved.

### T004 - Type-narrow pandas-stubs surfaced sites

Status: done
Owner: codex (executor); claude-code (orchestrator)
Source: TASK-003 REVIEW_PASSED follow-up (mypy.ini temporary suppressions)
Pending Queue ID: TASK-004
Scope: Type-narrowed bot/core/backtester.py:37 via `cast(int, index)` (added `cast` to the
      typing import); added explicit `None`-guard with `float("nan")` fallback in
      bot/strategies/llm_signal.py:240-241; removed `[mypy-bot.core.backtester]` and
      `[mypy-bot.strategies.llm_signal]` `disable_error_code` sections plus their comment
      block from mypy.ini. Conformance-only; no behavior change; no `# type: ignore`.
Review: REVIEW_PASSED -- 22/22 checklist items -- by feature-dev:code-reviewer at 2026-05-13.
       No follow-up defects. Cast invariant grounded in `candles_to_dataframe` postcondition
       `reset_index(drop=True)`. TASK-003 follow-up fully resolved.
Completed: 2026-05-13
Next action: None. /start-work cycle completed at commit-ready (no commit requested).

### TASK-003 - Clear pre-existing ruff/mypy debt

Status: done
Owner: codex (executor); claude-code (orchestrator)
Source: TASK-002 REVIEW_PASSED follow-up; feature.md NON_FUNCTIONAL_REQUIREMENTS (Maintainability)
Pending Queue ID: TASK-003
Scope: Cleared 26 ruff + 17 mypy errors via conformance-only changes. Modified
      bot/persistence/trade_logger.py (dead duplicate log_order removed; db_path retyped
      str | Path), bot/core/portfolio.py and bot/strategies/ensemble.py (E501 reformats),
      main.py and scripts/*.py (I001 + E402 + E501), requirements-dev.txt (+pandas-stubs,
      +types-PyYAML), and created mypy.ini with targeted ignore_missing_imports for
      ccxt / ccxt.async_support / pandas_ta plus two per-module disable_error_code
      sections for newly-surfaced out-of-scope errors.
Review: REVIEW_PASSED -- 25/25 checklist items -- by feature-dev:code-reviewer at 2026-05-12.
       mypy.ini decision judged ACCEPTABLE on all 5 sub-tests (narrowness, minimality,
       no hidden TASK-003 errors, allow-list constraint forced this, follow-up concrete).
Completed: 2026-05-12
Next action: None. Follow-up tracked as T004 (Type-narrow pandas-stubs surfaced sites) in
            NEXT.

### T001 - Define CI/CD pipeline

Status: done
Owner: codex (executor); claude-code (orchestrator)
Source: feature.md (CONSTRAINTS, NON_FUNCTIONAL_REQUIREMENTS); D009; D011 Gate 4
Pending Queue ID: TASK-002
Scope: GitHub Actions workflow with parallel test/lint/type-check jobs feeding a
      docker-build job (push: false). Created .github/workflows/ci.yml, Dockerfile,
      .dockerignore. No registry push, no deploy, no live-trading enablement.
Review: REVIEW_PASSED -- 21/21 checklist items -- by feature-dev:code-reviewer at 2026-05-12.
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
Memory Status: next-candidate
Owner: claude | user | codex | other
Source: feature.md | user | decision | bug
Scope: short description
Next action: exact next action
Blocker: blocker if any

Field notes:
- `Status` is the execution lifecycle marker. Allowed values: `active` (used in NOW),
  `blocked` (used in BLOCKED), `done` (used in DONE). Do NOT use `Status: pending` here --
  the authoritative pending execution queue lives in `workflow/tasks/pending.md` and uses
  its own state machine (PENDING, CLAIMED, CODEX_RUNNING, CODEX_DONE, REVIEW_RUNNING,
  COMPLETED, NEEDS_CORRECTION, REVIEW_FAILED, CODEX_FAILED, SKIPPED, BLOCKED).
- `Memory Status` is a memory-level label used EXCLUSIVELY for entries in the NEXT
  section. The only allowed value is `next-candidate`. Do NOT add `Memory Status` to
  entries in NOW, BLOCKED, or DONE -- those use `Status` instead.

## LINKS

- Project State
- Project Specification
- Setup Guide
