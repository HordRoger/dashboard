# Codex Output -- TASK-005

## Summary

Created `docs/deploy.md` (147 lines) -- the deployment and operations runbook for
trading-bot. All 12 required sections delivered. No existing file was modified.

## Files Changed

- `docs/deploy.md` -- new file (147 lines): deployment runbook covering prerequisites,
  clone/configure, env vars table, docker-compose.yml example, start/stop/update/rollback,
  logging, emergency shutdown, and live mode opt-in procedure.

## Commands Run

1. `Test-Path docs/deploy.md` -- False (confirmed not pre-existing)
2. Write `docs/deploy.md`
3. `git -C ... status --short` -- `?? docs/deploy.md` only; no existing files modified

## Test Results

N/A -- documentation only; no code changes; no pytest/ruff/mypy required.

## Compliance

- Only `docs/deploy.md` created. No existing file modified.
- No commit. No push.
- Plain ASCII. No BOM.

## Risks

None. Documentation only; no runtime behavior affected.

## Follow-up Tasks

None from this task. D011 Gate 4 (Operations) is now satisfied at the documentation level.
Remaining gates before live trading: Gate 1 (backtest), Gate 2 (30-day paper run), Gate 5 (operator approval).
