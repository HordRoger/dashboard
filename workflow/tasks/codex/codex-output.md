# Codex Output — TASK-014

## Status: CODEX_DONE

## Summary

Successfully wired `ResearchBacktester` (cost-aware) into all three CLI entry points as the
canonical backtest engine. Naive `Backtester` preserved for backward compat via `--engine simple`.

## Files Modified/Created

1. scripts/backtest.py -- added `--engine` flag (default: research); research path prints all cost-aware metrics.
2. scripts/backtest_run.py -- added `--engine` flag (default: research); same routing logic.
3. scripts/optimize_ma.py -- added `--engine` flag; research mode ranks by `net_annualized_sharpe_ratio` via ResearchBacktester.
4. bot/dashboard/service.py -- updated `_run_grid_search()` to use `run_grid_search_research`.
5. tests/test_script_backtest.py -- updated existing tests to use `--engine simple` explicitly.
6. tests/test_cli_engine_routing.py (NEW) -- 6 tests covering engine routing and metric output.

## Quality Gates

| Gate | Result |
|------|--------|
| pytest | PASS -- 138/138 (+6 new) |
| ruff | PASS -- 0 errors |
| mypy | PASS -- 0 errors (36 source files) |
| validate.py | PASS -- exit 0 |

## Completed At: 2026-05-17
