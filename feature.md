# Project Specification

## PURPOSE

trading-bot is an algorithmic cryptocurrency trading bot for Binance spot markets.
It supports paper trading (safe default), backtesting, and live trading.

Live trading is implemented and functional. It is high-risk. It requires explicit
user configuration and must not be treated as production-safe without independent
risk assessment and strategy validation.

## CURRENT_OBJECTIVE

Establish a documented, tested baseline with paper trading and backtesting as the
primary operating modes. Live trading is available but requires deliberate opt-in.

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
| Ollama (local) | LLM signal generation | llm_signal strategy only |
| Telegram Bot API | Trade notifications | Optional |

## FEATURES

### F001 — Paper trading

Status: implemented

Description:
Simulated trading using real Binance OHLCV data. Orders are not placed on any exchange.
Portfolio state is persisted to portfolio_state.json between runs. Paper trading is the
safe default operating mode and requires no API credentials.

Acceptance criteria:
- Orders do not reach Binance.
- Real Binance OHLCV candles are used for price reference.
- Portfolio state is saved after each cycle and reloadable on restart.
- RiskManager constraints are enforced identically to live mode.

### F002 — Live trading (Binance spot)

Status: implemented
Risk: HIGH — requires real API keys and explicit mode: live in config.yaml.

Description:
Executes real buy/sell orders on Binance spot markets via ccxt. Testnet mode is
available and recommended for initial validation. Live trading must not be enabled
without independent risk assessment and extended paper/testnet validation.

Acceptance criteria:
- API keys loaded from environment variables only (never from committed files).
- Testnet mode configurable via live_trading.testnet in config.yaml.
- RiskManager enforces max_position_pct, max_daily_loss_pct, max_drawdown_pct before
  every order.
- Retry logic with exponential backoff on transient exchange errors (3 attempts, 2s base).

### F003 — Standard backtesting

Status: implemented

Description:
Historical simulation of a strategy over OHLCV candles. Two entry points:
- scripts/backtest.py — loads candles from CSV, supports all four strategies.
- scripts/backtest_run.py — fetches live OHLCV from Binance via PaperExchange,
  supports ma and llm strategies.

Reports: total return %, Sharpe ratio (annualized per timeframe), max drawdown %,
trade count, final balance, equity curve.

Acceptance criteria:
- Rolling window signal computation (no lookahead bias).
- Equity curve recorded per candle.
- Sharpe ratio annualized using timeframe_to_periods_per_year().

### F004 — Research backtesting

Status: implemented

Description:
Cost-aware backtester for research-grade analysis. Models trading fees and slippage
explicitly. Tracks dual paths: gross (no costs) and net (with costs).

Requires a StrategyConfig domain object with:
- cost_assumptions.fee_rate_bps (trading fee in basis points)
- cost_assumptions.slippage_bps (estimated slippage in basis points)
- risk_params.max_position_fraction

Additional metrics vs standard backtester: gross_return_pct, net_return_pct,
total_fees_paid, total_slippage_cost, turnover_ratio, annualized_volatility_pct.

Acceptance criteria:
- Gross and net equity paths are computed independently.
- Fill price for buys: close * (1 + slippage_bps / 10_000).
- Fill price for sells: close * (1 - slippage_bps / 10_000).
- Turnover ratio = total traded notional / mean equity.

### F005 — Strategy: MA crossover

Status: implemented

Description:
EMA crossover strategy. BUY when fast EMA crosses above slow EMA. SELL on reverse
cross. Signal confidence is proportional to the EMA spread. Configurable fast_period
and slow_period (fast must be < slow).

Default config: fast_period=12, slow_period=20.

### F006 — Strategy: Mean reversion (Bollinger Bands + RSI)

Status: implemented

Description:
BUY when price < lower Bollinger Band and RSI < oversold threshold.
SELL when price > upper Bollinger Band and RSI > overbought threshold.
Signal confidence is proportional to distance from the band.

Default config: BB period=20, std=2, RSI period=14, oversold=30, overbought=70.

### F007 — Strategy: LLM signal (experimental)

Status: experimental

Description:
Generates signals by querying a locally running Ollama LLM. Passes lookback candles
and technical indicator values in a text prompt. Parses BUY/SELL/HOLD from response.
Falls back to HOLD on any LLM error. No external API calls.

Warning: LLM-generated signals are non-deterministic and have no proven edge. This
strategy must not be used in live trading without extensive validation and independent
statistical testing.

When used in backtest: each candle triggers one Ollama call. Use --limit low.

Default config: model=qwen2.5:7b-instruct, lookback=10, temperature=0.1.

### F008 — Strategy: Ensemble (majority vote)

Status: implemented

Description:
Combines multiple sub-strategies by majority vote. Returns the winning action if
>= min_agreement fraction of sub-strategies agree. Otherwise returns HOLD.
Signal confidence is the mean confidence of winning signals.
Sub-strategies are specified as a list in config.yaml.

Default config: min_agreement=0.6.

### F009 — Risk management

Status: implemented

Description:
RiskManager enforces hard limits before every order. Acts as a mandatory gate inside
TradingEngine. Orders that fail are dropped — they are not queued or retried.
Strategies cannot bypass the risk manager.

Limits (configured in config.yaml under live_trading):

| Limit | Config key | Default |
|---|---|---|
| Max position size | max_position_pct | 2% of portfolio value |
| Max daily loss | max_daily_loss_pct | 1% of portfolio value |
| Max drawdown from peak | max_drawdown_pct | 5% of portfolio value |

### F010 — Trade persistence

Status: implemented

Description:
All executed trades are written to trades.db (SQLite via aiosqlite). Records include
timestamp, side, amount, price, cost, signal, portfolio snapshot, and P&L.
Supports in-memory DB for tests.

### F011 — Telegram notifications

Status: implemented (optional)

Description:
Sends trade alerts via Telegram Bot API after each executed order. Disabled by default.
Configured via telegram section in config.yaml and credentials in .env.

### F012 — MA parameter grid search

Status: implemented

Description:
Grid search over EMA fast/slow period combinations for MACrossoverStrategy. Fetches
live OHLCV from Binance via PaperExchange. Ranks results by Sharpe ratio descending.
Outputs ASCII table to stdout only — no file is written.

Grid: fast ∈ {5, 7, 9, 12, 15, 20}, slow ∈ {20, 25, 30, 40, 50, 60}.
Skips combinations where fast >= slow.

## NON_FUNCTIONAL_REQUIREMENTS

Security:
- API keys must be set via environment variables or .env file only.
- config.yaml must not contain real credentials.
- .gitignore must block .env, *.db, *.log, portfolio_state.json.
- The system has no web interface or inbound network listener.
- For live trading: enable IP whitelisting on the Binance API key.

Reliability:
- Exchange calls use retry logic with exponential backoff (3 attempts, 2s base).
- TradingEngine handles SIGTERM for graceful shutdown.
- aiosqlite operations are async-safe.

Performance:
- Live trading readiness: defined 5-gate checklist (D011). Operator judgment alone is insufficient.
- Minimum annualized Sharpe ratio: >= 1.0, net of fees and costs, from strategy equity curve (D010, D011 Gate 1).
- Maximum drawdown: <= 20% from peak, from strategy equity curve (D011 Gate 1).
- ResearchBacktester is the canonical measurement instrument for all performance metrics.
- At least 30 consecutive days of paper trading required (D011 Gate 2).
- All five readiness gates (backtest, paper trading, risk, operations, manual approval) must
  pass before live mode is enabled. See D011 for complete policy.

Maintainability:
- ruff enforces style (E, F, W, I rules, line length 100, target py312).
- mypy type checking enabled.
- 18 test files (~1,786 lines of test code) cover all core modules.

## CONSTRAINTS

- Live trading requires explicit opt-in: mode: live in config.yaml AND real API keys.
- The bot trades one symbol at a time (single exchange, single asset pair per run).
- LLM strategy requires a locally running Ollama instance — no external LLM API.
- No multi-exchange support.
- No portfolio rebalancing across multiple assets.
- No web UI.
- No CI/CD pipeline in the current baseline.
- Paper and testnet results are not a guarantee of live performance.

## OUT_OF_SCOPE

- Multi-exchange arbitrage
- Portfolio rebalancing across multiple assets
- Order book or Level 2 data strategies
- Web dashboard or REST API
- Provider-specific cloud deployment automation (generic Docker/Compose runbook for Ubuntu VPS
  is in scope via T002 and D009; provider-specific automation is out of scope unless added
  by a future accepted decision)
- Automated live deployment pipeline

## OPEN_QUESTIONS

None. All open questions resolved (Q6: D009, Q7: D010, Q8: D011, 2026-05-12).

## LINKS

- [[docs/architecture.md|Architecture]]
- [[docs/setup.md|Setup Guide]]
- [[workflow/memory/PROJECT-STATE.md|Project State]]
- [[workflow/memory/ACTIVE-TASKS.md|Active Tasks]]
- [[workflow/memory/DECISIONS.md|Decisions]]
- [[workflow/memory/PROJECT-LEXICON.md|Project Lexicon]]
