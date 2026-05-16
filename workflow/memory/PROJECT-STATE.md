# Project State

## CURRENT_OBJECTIVE

Establish a documented, tested baseline with paper trading and backtesting as the
primary operating modes. Live trading is available but requires deliberate opt-in.

## CURRENT_PHASE

baseline -- core modules complete, CI/Docker pipeline added, deployment runbook missing.

## CURRENT_STACK

Python 3.12, ccxt >=4.3.0, pandas >=2.2.0, pydantic v2, aiosqlite, ollama (optional),
PyYAML, pytest, ruff, mypy.

## CURRENT_ARCHITECTURE

Async layered:
- config: config.yaml + .env -> pydantic AppSettings (env vars > .env > YAML)
- engine: TradingEngine async loop (bot/core/engine.py)
- exchanges: PaperExchange | BinanceExchange via Exchange ABC
- strategies: MACrossover | MeanReversion | LLMSignal [experimental] | Ensemble via Strategy ABC
- indicators: EMA, RSI, MACD, Bollinger Bands (bot/indicators/technical.py)
- portfolio: Portfolio dataclass - cash + positions, serialized to portfolio_state.json
- risk: RiskManager - mandatory order gate (max_position_pct, max_daily_loss_pct, max_drawdown_pct)
- persistence: TradeLogger -> trades.db via aiosqlite
- notifications: TelegramNotifier (optional)

Backtest path is separate from live path. See docs/architecture.md.

Two backtester classes:
- Backtester (bot/core/backtester.py): simple, no cost modeling.
- ResearchBacktester (bot/core/research_backtester.py): cost-aware, requires StrategyConfig.

## LAST_KNOWN_STATUS

TASK-006..TASK-011 completed as of 2026-05-16. Test count is now 115 (was 94 baseline).
D011 startup guard (TASK-007) in place. Paper mode RiskManager wired (TASK-006).
ResearchBacktester net Sharpe added (TASK-008). BinanceExchange retry/backoff added (TASK-009).
Env var contract aligned (TASK-010). Dashboard test suite added (TASK-011).
TASK-012 (documentation reconciliation) completed at 2026-05-17.
docs/setup.md and docs/architecture.md corrections applied. All gates passing.

## ACTIVE_AREA

No active task. All defined tasks completed. Remaining work before live trading:
D011 Gate 1 (backtest Sharpe >= 1.0), Gate 2 (>= 30 days paper run), Gate 5 (operator
approval). No next task candidate registered.

## BLOCKERS

None. All open questions resolved (D009, D010, D011, 2026-05-12).

## RECENTLY_UNBLOCKED

- T001 (CI/CD pipeline): completed and committed in 00ffd12 (2026-05-12).
- T002 (deployment runbook): unblocked by D009 (2026-05-12).
- T003 (performance thresholds): resolved by D010 + D011 (2026-05-12).

## OPERATIONAL_RULES

- Project CLAUDE.md defines local execution rules.
- feature.md is the source of truth for project specification.
- workflow/memory contains compact operational memory.
- Global CLAUDE-OPS memory defines reusable method only.
- Live trading: explicitly configured, high-risk, not production-certified.
- LLM strategy: experimental, not validated for live use.
