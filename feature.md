# Project Specification

## PURPOSE

trading-bot is an algorithmic cryptocurrency trading bot for Binance spot markets.
It supports paper trading, standard backtesting, research backtesting, a local operator
dashboard, and live trading.

Paper trading is the safe default. Live trading exists and can place real orders, but
the project is **not live-ready by policy or by implementation guardrails yet**.

## CURRENT_SNAPSHOT

Audited: 2026-05-16

Current operating surfaces:
- CLI bot runtime via `main.py`
- research and utility scripts under `scripts/`
- local-only operator dashboard via `dashboard_server.py`
- human-friendly usage guide via `README.md`

Current validation baseline:
- `python scripts/validate.py` passes
- pytest: 94 tests passing
- ruff: passing
- mypy: passing

Current product posture:
- **Paper trading / backtesting / local dashboard:** usable today
- **Live trading:** implemented, but still requires safety hardening and explicit readiness
  enforcement before it should be treated as operationally ready
- **Main debt type:** not missing core modules, but several mismatches between intended
  behavior, documented behavior, and runtime behavior

## CURRENT_OBJECTIVE

Consolidate the operational baseline and close the remaining safety, readiness, and
documentation gaps before live trading is considered eligible for real use.

## STACK

| Component | Library / Tool | Version |
|---|---|---|
| Language | Python | 3.12+ |
| Exchange API | ccxt | >=4.3.0 |
| Data processing | pandas | >=2.2.0 |
| Technical indicators | pandas-ta | >=0.3.14b0 (optional, fallback to pandas) |
| Configuration | pydantic + pydantic-settings | >=2.7.0 / >=2.3.0 |
| Async SQLite | aiosqlite | >=0.20.0 |
| Env vars | python-dotenv | >=1.0.0 |
| LLM inference (opt.) | ollama | >=0.2.0 (local only) |
| Config format | PyYAML | >=6.0.1 |
| Test runner | pytest + pytest-asyncio | >=8.0.0 / >=0.23.0 |
| Linter | ruff | >=0.4.0 |
| Type checker | mypy | >=1.10.0 |

External services:

| Service | Purpose | Required for |
|---|---|---|
| Binance API | OHLCV fetch + live orders | Live mode (authenticated); paper mode (public OHLCV only) |
| Ollama (local) | LLM signal generation | `llm_signal` strategy only |
| Telegram Bot API | Trade notifications | Optional |

## IMPLEMENTATION_AUDIT

| Area | Current state | Notes |
|---|---|---|
| Paper trading | implemented with gap | Real OHLCV + simulated fills work, but `RiskManager` is not currently wired into paper mode |
| Live trading | implemented with gaps | Binance spot path exists, but live-readiness gates are documented rather than enforced in code |
| Standard backtesting | implemented | CSV and live-OHLCV flows work |
| Research backtesting | implemented with gap | Cost modeling exists, but net annualized Sharpe is not yet exposed |
| Risk management | implemented with gap | Mandatory in live path; not yet parity-matched in paper path |
| Persistence | implemented | SQLite trade log + paper portfolio state |
| Dashboard | implemented with follow-up work | Operative locally; lacks dedicated automated tests and is not packaged in current Docker image |
| Deployment / CI | implemented | GitHub Actions, Dockerfile, `.dockerignore`, and runbook present |
| Documentation | partially aligned | `README.md` added; some older docs / memory still drift from current behavior |

## FEATURES

### F001 - Paper trading

Status: implemented with gap

Description:
Simulated trading using real Binance OHLCV data. Orders are not placed on any exchange.
Portfolio state is persisted to `portfolio_state.json` between runs. Paper trading is
the safe default operating mode and requires no API credentials.

Verified today:
- Orders do not reach Binance.
- Real Binance OHLCV candles are used for price reference.
- Portfolio state is saved and reloadable.

Open gap:
- `RiskManager` is **not currently enforced in paper mode**, so paper/live behavior is
  not yet identical.

### F002 - Live trading (Binance spot)

Status: implemented with gaps
Risk: HIGH - places real orders when enabled.

Description:
Executes real buy/sell orders on Binance spot markets via ccxt. Testnet mode is available
and recommended for initial validation.

Verified today:
- Binance exchange adapter exists.
- Testnet mode is configurable.
- `RiskManager` is enforced before live orders.

Open gaps:
- Live-readiness gates from D011 are documented but not enforced by runtime startup.
- Retry/backoff exists for OHLCV fetches, but not yet for order placement.
- The current loader reads nested env names such as `EXCHANGE__API_KEY`; older docs still
  mention friendlier aliases such as `BINANCE_API_KEY`.
- The config model still accepts credential values from YAML if an operator places them there;
  "environment only" is policy, not a hard runtime guarantee yet.

### F003 - Standard backtesting

Status: implemented

Description:
Historical simulation of a strategy over OHLCV candles. Two entry points:
- `scripts/backtest.py` - loads candles from CSV, supports all four strategies
- `scripts/backtest_run.py` - fetches live OHLCV from Binance via `PaperExchange`,
  supports MA and LLM strategy paths

Reports:
- total return %
- annualized Sharpe ratio
- max drawdown %
- trade count
- final balance
- equity curve

Verified:
- Rolling-window signal computation is used.
- Equity curve is recorded per candle.
- Sharpe annualization uses timeframe-aware scaling.

### F004 - Research backtesting

Status: implemented with gap

Description:
Cost-aware backtester for research-grade analysis. Models trading fees and slippage
explicitly. Tracks gross and net equity paths separately.

Current metrics:
- `gross_return_pct`
- `net_return_pct`
- `total_fees_paid`
- `total_slippage_cost`
- `turnover_ratio`
- `max_drawdown_pct`
- `annualized_volatility_pct`

Open gap:
- D010 / D011 name the research path as the canonical live-readiness instrument, but
  `ResearchBacktester` does not yet expose net annualized Sharpe ratio.

### F005 - Strategy: MA crossover

Status: implemented

Description:
EMA crossover strategy. BUY when fast EMA crosses above slow EMA. SELL on reverse cross.
Signal confidence is proportional to the EMA spread.

Default config: `fast_period=12`, `slow_period=20`

### F006 - Strategy: Mean reversion (Bollinger Bands + RSI)

Status: implemented

Description:
BUY when price falls below the lower Bollinger Band and RSI is oversold.
SELL when price rises above the upper Bollinger Band and RSI is overbought.

Default config:
- BB period = 20
- BB std = 2
- RSI period = 14
- oversold = 30
- overbought = 70

### F007 - Strategy: LLM signal (experimental)

Status: experimental

Description:
Queries a locally running Ollama model with recent candles and technical indicator context.
Parses BUY / SELL / HOLD from the response and falls back to HOLD on any LLM error.

Warnings:
- outputs are non-deterministic
- no proven trading edge
- not suitable for live mode without independent validation
- one LLM call is made per candle in backtests, so use a low `--limit`

### F008 - Strategy: Ensemble (majority vote)

Status: implemented

Description:
Combines multiple sub-strategies by vote. Returns the winning action only when the
configured agreement threshold is met; otherwise returns HOLD.

Default config: `min_agreement=0.6`

### F009 - Risk management

Status: implemented with gap

Description:
`RiskManager` enforces hard limits before orders. Failed checks drop the order immediately;
orders are not queued or retried.

Configured limits:

| Limit | Config key | Default |
|---|---|---|
| Max position size | `max_position_pct` | 2% of portfolio value |
| Max daily loss | `max_daily_loss_pct` | 1% of portfolio value |
| Max drawdown from peak | `max_drawdown_pct` | 5% of portfolio value |

Open gap:
- enforced in live mode today, but not yet in paper mode

### F010 - Trade persistence

Status: implemented

Description:
Executed trades are written to `trades.db` using async SQLite. Records include timestamp,
side, amount, price, cost, signal, portfolio snapshot, and P&L.

### F011 - Telegram notifications

Status: implemented (optional)

Description:
Sends trade alerts through Telegram after executed orders. Disabled by default.

### F012 - MA parameter grid search

Status: implemented

Description:
Grid search over EMA fast/slow combinations for `MACrossoverStrategy`, using live Binance
OHLCV through `PaperExchange` and ranking by Sharpe ratio.

Grid:
- fast in `{5, 7, 9, 12, 15, 20}`
- slow in `{20, 25, 30, 40, 50, 60}`

### F013 - Local operator dashboard

Status: implemented with follow-up work

Description:
Local-only web dashboard served by `dashboard_server.py`. It reuses the real trading
engine, config model, trade persistence, standard backtesting, research backtesting,
and MA grid search.

Capabilities:
- portfolio / risk / status inspection
- live market chart from Binance OHLCV
- config editing with automatic YAML backup before overwrite
- start / stop controls
- manual single-cycle execution
- standard backtest
- research backtest
- MA grid search

Safety:
- binds to `127.0.0.1` by default
- does not expose API secrets in dashboard responses
- requires explicit live confirmation before manual or continuous live execution

Open gaps:
- no dedicated automated test suite yet
- not included in the current Docker image / runbook path

## NON_FUNCTIONAL_REQUIREMENTS

Security:
- API keys must not be committed.
- `config.yaml` ships with empty credential placeholders.
- `.gitignore` blocks `.env`, `*.db`, `*.log`, and `portfolio_state.json`.
- The dashboard is local-only by default (`127.0.0.1`) and is not intended for public exposure.
- For live trading: Binance API keys should be IP-whitelisted and spot-only.
- Current gap: env-variable contract and documentation are not fully aligned yet.

Reliability:
- OHLCV fetches use retry logic with exponential backoff (3 attempts, 2s base).
- `TradingEngine` handles SIGTERM for graceful shutdown.
- `aiosqlite` operations are async-safe.
- Current gap: order placement retry/backoff is not yet implemented.

Performance / readiness:
- Live trading readiness is defined by D011's five gates.
- Minimum annualized Sharpe target: >= 1.0, net of fees and costs, from the strategy equity curve.
- Maximum drawdown target: <= 20%.
- At least 30 consecutive days of paper trading are required before live trading.
- Current gap: these gates are documented policy, not fully enforced by code yet.
- Current gap: research backtesting does not yet expose the net Sharpe metric required by Gate 1.

Maintainability:
- `ruff` enforces style.
- `mypy` type checking is enabled.
- Current validation baseline: 94 passing tests across 18 test files.
- `python scripts/validate.py` is the local quality gate command.

## CONSTRAINTS

- The bot trades one symbol at a time.
- It supports one exchange path at a time.
- LLM strategy requires a locally running Ollama instance.
- No multi-exchange support.
- No portfolio rebalancing across multiple assets.
- Dashboard is local-operator tooling, not a public multi-user web product.
- Paper, backtest, and testnet results are not guarantees of live performance.

## OUT_OF_SCOPE

- Multi-exchange arbitrage
- Portfolio rebalancing across multiple assets
- Order book or Level 2 data strategies
- Public internet-exposed dashboard
- Provider-specific cloud deployment automation
- Automated live deployment pipeline

## TASKS

### Completed tasks

| Task | Status | Outcome |
|---|---|---|
| T000 - Documentation and memory migration | done | Core docs and project memory created |
| T001 - CI/CD pipeline | done | GitHub Actions + Docker build path added |
| T002 - Deployment runbook | done | `docs/deploy.md` added |
| T003 - Performance thresholds | done | D010 / D011 live-readiness policy defined |
| T004 - Type-narrow pandas-stubs surfaced sites | done | Temporary mypy suppressions removed |
| T005 - Local operator dashboard | done | Local dashboard implemented |
| T006 - Human-friendly README | done | `README.md` added |

### Missing / recommended next tasks

| Task | Priority | Why it exists |
|---|---|---|
| T007 - Enforce risk parity in paper mode | high | Paper mode currently bypasses `RiskManager`, contradicting intended parity with live mode |
| T008 - Enforce live-readiness gates in runtime | high | D011 exists as policy, but startup does not block unsafe live execution |
| T009 - Add net Sharpe to research path and readiness reporting | high | Gate 1 requires a metric that the canonical research backtester does not yet emit |
| T010 - Harden live order execution retries | high | Retry logic currently covers OHLCV fetches, not order placement |
| T011 - Normalize config / env variable contract | high | Runtime expects nested env names while older docs describe different names |
| T012 - Add dashboard tests and deployment packaging | medium | Dashboard works locally but lacks automated coverage and current Docker inclusion |
| T013 - Reconcile documentation and memory drift | medium | `README.md` is current, but older setup / memory files still describe stale behavior |
| T014 - Add live-readiness evidence capture | medium | Paper-trading duration and operator approval are required by policy but not represented as enforceable runtime evidence |

## OPEN_QUESTIONS

No unresolved product questions remain from Q6 / Q7 / Q8. The remaining work is implementation
debt and operational hardening, tracked in the task list above.

## LINKS

- Architecture
- Setup Guide
- Project State
- Active Tasks
- Decisions
- Project Lexicon

## Generated Task Index

- TASK-ID: TASK-001
  Source Feature: NON_FUNCTIONAL_REQUIREMENTS (Maintainability)
  Source Seed: legacy-import
  Pending Task State: COMPLETED
  Last Sync: 2026-05-16
- TASK-ID: TASK-002
  Source Feature: T001 (ACTIVE-TASKS.md) — feature.md CONSTRAINTS, NON_FUNCTIONAL_REQUIREMENTS, D009, D011 Gate 4
  Source Seed: legacy-import
  Pending Task State: COMPLETED
  Last Sync: 2026-05-16
- TASK-ID: TASK-003
  Source Feature: NON_FUNCTIONAL_REQUIREMENTS (Maintainability) - lint/type-check debt blocking CI green (TASK-002 follow-up)
  Source Seed: legacy-import
  Pending Task State: COMPLETED
  Last Sync: 2026-05-16
- TASK-ID: TASK-004
  Source Feature: T004 (ACTIVE-TASKS.md NEXT) - TASK-003 follow-up: properly type-narrow pandas-stubs surfaced sites
  Source Seed: legacy-import
  Pending Task State: COMPLETED
  Last Sync: 2026-05-16
- TASK-ID: TASK-005
  Source Feature: T002 (ACTIVE-TASKS.md NEXT) -- feature.md, D009, D011 Gate 4
  Source Seed: legacy-import
  Pending Task State: COMPLETED
  Last Sync: 2026-05-16
- TASK-ID: TASK-006
  Source Feature: T007 -- feature.md F001, F009
  Source Seed: legacy-import
  Pending Task State: COMPLETED
  Last Sync: 2026-05-16
- TASK-ID: TASK-007
  Source Feature: T008 -- feature.md F002, NON_FUNCTIONAL_REQUIREMENTS
  Source Seed: legacy-import
  Pending Task State: PENDING
  Last Sync: 2026-05-16
- TASK-ID: TASK-008
  Source Feature: T009 -- feature.md F004, NON_FUNCTIONAL_REQUIREMENTS
  Source Seed: legacy-import
  Pending Task State: COMPLETED
  Last Sync: 2026-05-16
- TASK-ID: TASK-009
  Source Feature: T010 -- feature.md F002, NON_FUNCTIONAL_REQUIREMENTS
  Source Seed: legacy-import
  Pending Task State: COMPLETED
  Last Sync: 2026-05-16
- TASK-ID: TASK-010
  Source Feature: T011 -- feature.md F002, NON_FUNCTIONAL_REQUIREMENTS
  Source Seed: legacy-import
  Pending Task State: COMPLETED
  Last Sync: 2026-05-16
- TASK-ID: TASK-011
  Source Feature: T012 -- feature.md F013
  Source Seed: legacy-import
  Pending Task State: COMPLETED
  Last Sync: 2026-05-16
- TASK-ID: TASK-012
  Source Feature: T013 -- feature.md IMPLEMENTATION_AUDIT, Documentation
  Source Seed: legacy-import
  Pending Task State: COMPLETED
  Last Sync: 2026-05-17
- TASK-ID: TASK-013
  Source Feature: T014 -- feature.md F002, NON_FUNCTIONAL_REQUIREMENTS
  Source Seed: legacy-import
  Pending Task State: COMPLETED
  Last Sync: 2026-05-17
