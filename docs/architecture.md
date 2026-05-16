# Architecture

## Overview

trading-bot is an async Python trading system for Binance spot markets. It supports
three operating modes: paper trading (safe default), live trading (high-risk, explicit
opt-in required), and backtesting (offline simulation), plus a local-only operator
dashboard.

The system is not production-certified. Live trading must not be enabled without
independent risk assessment and extended strategy validation.

## Module Map

```
bot/
├── dashboard/       Local dashboard service layer
├── config/          Configuration loading (Pydantic AppSettings)
├── core/            TradingEngine, Portfolio, Backtester, ResearchBacktester, BacktestResult, DataFeed, Logging
├── data/            BacktestRunner (CSV), HistoryDownloader (Binance → CSV)
├── exchanges/       Exchange ABC, PaperExchange, BinanceExchange
├── indicators/      EMA, RSI, MACD, Bollinger Bands
├── notifications/   TelegramNotifier (optional)
├── persistence/     TradeLogger → trades.db (aiosqlite)
├── risk/            RiskManager (mandatory order gate)
└── strategies/      Strategy ABC, MACrossover, MeanReversion, LLMSignal, Ensemble, domain models

scripts/
├── backtest.py          CSV input, all four strategies, summary output
├── backtest_run.py      Live Binance OHLCV, ma or llm strategy, summary output
├── download_history.py  Fetch historical OHLCV → CSV
└── optimize_ma.py       MA parameter grid search → stdout ASCII table

main.py              Live / paper trading entry point
dashboard_server.py  Local dashboard HTTP server (127.0.0.1 by default)
config.yaml          Trading configuration (safe to commit — no secrets)
.env                 Secret credentials (gitignored)
```

## Live / Paper Trading Path

```
config.yaml + .env
    → bot/config/settings.py  (AppSettings: env vars > .env > YAML)
        → main.py
            → bot/core/engine.py  (TradingEngine — async loop)
                ├── exchange.fetch_ohlcv()
                │       PaperExchange   — real Binance OHLCV, simulated orders [safe]
                │       BinanceExchange — real Binance OHLCV, real orders [HIGH RISK]
                ├── candles_to_dataframe()
                ├── strategy.generate_signal(dataframe) → Signal
                │       MACrossoverStrategy
                │       MeanReversionStrategy
                │       LLMSignalStrategy   [experimental, local Ollama only]
                │       EnsembleStrategy
                ├── risk_manager.check_order(signal, portfolio) → bool
                │       Dropped if limit exceeded — not queued, not retried
                ├── exchange.create_order()
                ├── portfolio.apply_order()
                ├── trade_logger.log_order()    → trades.db
                ├── telegram_notifier.send()    [optional]
                └── portfolio.save_json()       → portfolio_state.json
```

## Backtest Path

```
Historical candles
    ├── CSV file (via bot/data/backtest_runner.py)       ← scripts/backtest.py
    └── Live Binance OHLCV (via PaperExchange)           ← scripts/backtest_run.py

    → Backtester (bot/core/backtester.py)
        Simple simulation — no fees, no slippage.
        Returns BacktestResult: total_return_pct, sharpe_ratio, max_drawdown_pct,
        num_trades, equity_curve, final_balance, final_position.
        Used by: backtest.py, backtest_run.py, optimize_ma.py.

    → ResearchBacktester (bot/core/research_backtester.py)
        Cost-aware simulation — models fee_rate_bps and slippage_bps.
        Requires StrategyConfig (bot/strategies/domain.py).
        Tracks dual paths: gross (no costs) and net (with costs).
        Returns ResearchBacktestResult: gross_return_pct, net_return_pct,
        total_fees_paid, total_slippage_cost, turnover_ratio, max_drawdown_pct,
        num_trades, equity_curve, annualized_volatility_pct.

scripts/optimize_ma.py
    Grid search: fast ∈ {5,7,9,12,15,20}, slow ∈ {20,25,30,40,50,60}.
    Fetches live OHLCV via PaperExchange. Uses Backtester (no cost modeling).
    Ranks by Sharpe ratio. Outputs ASCII table to stdout. No file written.
```

## Dashboard Path

```
browser
    → dashboard_server.py
        → bot/dashboard/service.py
            ├── load_settings() / save_config()
            ├── build_engine() / TradingEngine.run_once()
            ├── PaperExchange.fetch_ohlcv()          → chart data
            ├── TradeLogger / trades.db              → trade history
            ├── Backtester                           → standard backtest
            ├── ResearchBacktester                   → cost-aware backtest
            └── optimize_ma.run_grid_search()        → MA grid search
```

The server binds to `127.0.0.1` by default, keeps API secrets out of JSON responses,
and requires explicit confirmation before any live-mode execution.

## Data Flow: Single Trading Cycle

```
1.  TradingEngine.run_once()
2.    exchange.fetch_ohlcv(symbol, timeframe, limit)
3.    candles_to_dataframe(candles)                     # validate, sort, numeric
4.    strategy.generate_signal(dataframe)               # → Signal(action, confidence, reason)
5.    risk_manager.check_order(signal, portfolio)       # → bool
6.    if allowed:
7.      exchange.create_order(symbol, side, amount, price)
8.      portfolio.apply_order(order)
9.      trade_logger.log_order(order, portfolio)        # → trades.db
10.     telegram_notifier.send(message)                 # if configured
11.   portfolio.save_json(portfolio_state.json)
```

## Configuration Loading

AppSettings priority chain (highest to lowest):

```
1. Environment variables   (EXCHANGE__API_KEY, etc.)
2. .env file               (python-dotenv)
3. config.yaml defaults
```

config.yaml is safe to commit — it contains empty string placeholders for all secrets.
Real API keys must be set via environment variables or the .env file.
The .env file is gitignored.

## Exchange Abstraction

Both exchanges implement the Exchange ABC:

```python
class Exchange(ABC):
    async def fetch_ohlcv(symbol, timeframe, limit) -> list[dict]
    async def create_order(symbol, side, amount, price) -> dict
    async def get_balance() -> dict[str, float]
    async def cancel_order(order_id, symbol) -> dict
```

| Class | OHLCV source | Orders | Auth required |
|---|---|---|---|
| PaperExchange | Binance public API (real) | In-memory simulation | No |
| BinanceExchange | Binance API (real) | Real Binance spot | Yes (API key + secret) |

TradingEngine is exchange-agnostic. Switching between paper and live requires only
a config change (`mode` in config.yaml).

## Risk Management

RiskManager enforces three hard limits before every order:

| Limit | Config key | Default |
|---|---|---|
| Max position size | live_trading.max_position_pct | 2% of portfolio value |
| Max daily loss | live_trading.max_daily_loss_pct | 1% of portfolio value |
| Max drawdown from peak | live_trading.max_drawdown_pct | 5% of portfolio value |

Orders that fail are dropped immediately. RiskManager is not advisory — it cannot
be bypassed by any strategy. Configuration is in config.yaml.

## Strategy Architecture

```
Strategy (ABC)
    generate_signal(candles: DataFrame) -> Signal

Signal (frozen dataclass)
    action:      SignalType (BUY | SELL | HOLD)
    confidence:  float [0, 1]
    reason:      str
    limit_price: float | None
```

| Strategy | Key inputs | Signal logic |
|---|---|---|
| MACrossoverStrategy | fast_period, slow_period | BUY: fast EMA crosses above slow; SELL: reverse cross |
| MeanReversionStrategy | BB period, std, RSI period, thresholds | BUY: price < lower BB and RSI < oversold |
| LLMSignalStrategy | Ollama model, lookback, temperature | Prompt → local Ollama → parse BUY/SELL/HOLD |
| EnsembleStrategy | list of strategies, min_agreement | Majority vote; HOLD if < min_agreement agrees |

## LLM Strategy (Experimental)

LLMSignalStrategy communicates with a locally running Ollama instance only. No
external API calls or API keys are required. Each signal generation makes one HTTP
call to localhost Ollama. In backtests: each candle triggers one Ollama call —
use `--limit` low.

The strategy falls back to HOLD on any LLM error. Outputs are non-deterministic:
backtests are not reproducible across runs. The strategy has no proven statistical
edge and must not be used in live trading without independent validation.

## Backtester Comparison

| Property | Backtester | ResearchBacktester |
|---|---|---|
| Fees | No | Yes (fee_rate_bps) |
| Slippage | No | Yes (slippage_bps) |
| Position sizing | order_fraction of cash | max_position_fraction of cash |
| Config object | None required | StrategyConfig required |
| Result type | BacktestResult | ResearchBacktestResult |
| Gross vs net tracking | Not tracked | Tracked separately |
| Annualized volatility | No | Yes |
| Turnover ratio | No | Yes |
| Used by | backtest.py, backtest_run.py, optimize_ma.py | Research workflows |

Neither backtester guarantees live performance. Backtest results are not a substitute
for live validation.

## Persistence

| Artifact | Path | Format | Gitignored |
|---|---|---|---|
| Trade history | trades.db | SQLite (aiosqlite) | Yes |
| Portfolio state | portfolio_state.json | JSON | Yes |
| Historical candles | data/ | CSV | Yes (/data/ rule) |
| Application logs | app.stdout.log, app.stderr.log | Text | Yes |

## Security Notes

- API keys must never be committed. Use .env or environment variables only.
- config.yaml contains empty string placeholders — safe to commit.
- .gitignore blocks: .env, .env.*, *.db, *.log, portfolio_state.json, data/.
- The dashboard listens only on `127.0.0.1` by default and is intended for local operator use.
- For live trading: enable IP whitelisting on the Binance API key. Restrict API key
  permissions to spot trading only. Do not enable withdrawal permissions.

## LINKS

- Project Specification
- Setup Guide
- Project State
- Decisions
- Project Lexicon
