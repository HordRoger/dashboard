# Project State

## CURRENT_OBJECTIVE

Establish a documented, tested baseline with paper trading and backtesting as the
primary operating modes. Live trading is available but requires deliberate opt-in.

## CURRENT_PHASE

baseline — core modules complete, documentation migrated, no CI/CD, no deployment runbook.

## CURRENT_STACK

Python 3.12, ccxt >=4.3.0, pandas >=2.2.0, pydantic v2, aiosqlite, ollama (optional),
PyYAML, pytest, ruff, mypy.

## CURRENT_ARCHITECTURE

Async layered:
- config: config.yaml + .env → pydantic AppSettings (env vars > .env > YAML)
- engine: TradingEngine async loop (bot/core/engine.py)
- exchanges: PaperExchange | BinanceExchange via Exchange ABC
- strategies: MACrossover | MeanReversion | LLMSignal [experimental] | Ensemble via Strategy ABC
- indicators: EMA, RSI, MACD, Bollinger Bands (bot/indicators/technical.py)
- portfolio: Portfolio dataclass — cash + positions, serialized to portfolio_state.json
- risk: RiskManager — mandatory order gate (max_position_pct, max_daily_loss_pct, max_drawdown_pct)
- persistence: TradeLogger → trades.db via aiosqlite
- notifications: TelegramNotifier (optional)

Backtest path is separate from live path. See docs/architecture.md.

Two backtester classes:
- Backtester (bot/core/backtester.py): simple, no cost modeling.
- ResearchBacktester (bot/core/research_backtester.py): cost-aware, requires StrategyConfig.

## LAST_KNOWN_STATUS

Core modules complete with 18 test files (~1,786 lines). Documentation populated from source
(feature.md, docs/architecture.md, docs/setup.md, workflow/memory). Single baseline git commit.

## ACTIVE_AREA

Documentation complete. No active implementation task.

## BLOCKERS

- No CI/CD pipeline defined (T001).
- No deployment runbook — live trading deployment target is unspecified (Q6, T002).
- Accepted performance thresholds not defined (Q7, Q8, T003).

## OPERATIONAL_RULES

- Project CLAUDE.md defines local execution rules.
- feature.md is the source of truth for project specification.
- workflow/memory contains compact operational memory.
- Global CLAUDE-OPS memory defines reusable method only.
- Live trading: explicitly configured, high-risk, not production-certified.
- LLM strategy: experimental, not validated for live use.

## LINKS

- [[feature.md|Project Specification]]
- [[docs/architecture.md|Architecture]]
- [[docs/setup.md|Setup Guide]]
- [[workflow/memory/ACTIVE-TASKS.md|Active Tasks]]
- [[workflow/memory/DECISIONS.md|Decisions]]
