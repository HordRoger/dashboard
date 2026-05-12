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

### T004 - Type-narrow pandas-stubs surfaced sites

Memory Status: next-candidate
Owner: user
Source: TASK-003 REVIEW_PASSED follow-up (mypy.ini temporary suppressions)
Scope: Properly type-narrow the two source sites that pandas-stubs surfaced as new mypy
      errors after TASK-003 (they were outside the TASK-003 allow-list and resolved with
      temporary per-module disable_error_code suppressions in mypy.ini):
      - bot/core/backtester.py:37 -- `index + 1` where `index` is `Hashable` per pandas-stubs
        iterrows typing. Narrow with explicit cast or refactor to a typed integer index.
      - bot/strategies/llm_signal.py:240-241 -- `pd.to_numeric` on `Any | None`. Add explicit
        not-None guard or cast.
      After both source fixes pass mypy bot/, remove the two `[mypy-bot.core.backtester]`
      and `[mypy-bot.strategies.llm_signal]` `disable_error_code` sections from mypy.ini.
Acceptance: ruff 0 errors, mypy bot/ 0 errors, pytest 94/94 PASS, scripts/validate.py
            exit 0.
Next action: Claim as a new pending TASK-NNN cycle when the operator selects it.
Blocker: none

## BLOCKED

No blocked task registered.

## PENDING

No additional pending tasks.

## DONE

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
Review: REVIEW_PASSED — 25/25 checklist items — by feature-dev:code-reviewer at 2026-05-12.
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
