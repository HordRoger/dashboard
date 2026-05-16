# Setup Guide

## Warning

This bot can place real orders on Binance if `mode: live` is set in config.yaml with
real API keys. Paper trading (default) and testnet modes do not place real orders.
Never enable live mode without independent risk assessment and extended strategy
validation. Losses from live trading are real.

## Prerequisites

- Python 3.12 or later
- pip
- Network access to Binance public API (required for OHLCV in paper mode)
- Binance account with API key and secret (required for live mode only)
- Ollama running locally (required for `llm_signal` strategy only)
- Telegram bot token and chat ID (required for notifications only)

## Install

```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt   # dev and test tools
```

## Configuration

### 1. Set environment variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

The `.env` file uses the double-underscore (`__`) convention for nested configuration.
For example, `EXCHANGE__API_KEY` sets the API key for the exchange configuration section.

Edit `.env` with your credentials:

```env
# Binance Exchange Configuration
EXCHANGE__API_KEY=your_key_here
EXCHANGE__API_SECRET=your_secret_here

# Telegram Notifications (optional)
TELEGRAM__TOKEN=your_token_here
TELEGRAM__CHAT_ID=your_chat_id_here
```

The `.env` file is gitignored. Never commit it.

Binance API keys are not required for paper trading (public OHLCV only) but are
required for live mode.

### 2. Edit config.yaml

Key settings:

```yaml
mode: paper             # paper (safe default) | live (high-risk, explicit opt-in)
order_fraction: 0.10    # fraction of available cash used per buy order

exchange:
  name: binance
  symbol: BTC/USDT
  timeframe: 1h         # 1m | 5m | 15m | 1h | 4h | 1d

paper_trading:
  initial_balance_usdt: 10000.0

live_trading:
  testnet: true         # use Binance testnet; set false only for real live trading
  max_position_pct: 0.02
  max_daily_loss_pct: 0.01
  max_drawdown_pct: 0.05

strategy:
  name: ma_crossover    # ma_crossover | mean_reversion | llm_signal | ensemble
  params:
    fast_period: 12
    slow_period: 20
```

Configuration loading priority: environment variables > .env file > config.yaml.

## Run Paper Trading (safe default)

Ensure `mode: paper` in config.yaml, then:

```bash
python main.py
```

Portfolio state is saved to `portfolio_state.json` between runs. Trade history is
saved to `trades.db`. Both are gitignored.

## Run Local Dashboard

The dashboard binds to localhost only by default and controls the real bot runtime:

```bash
python dashboard_server.py
```

Then open:

```text
http://127.0.0.1:8765
```

From the dashboard you can:
- inspect portfolio, risk, signals, and persisted trades
- save config changes (the server creates a timestamped backup of `config.yaml`)
- start/stop the bot
- run a single trading cycle
- run standard backtests, research backtests, and MA grid search

Live actions remain guarded: when `mode: live` is selected, the dashboard requires
an explicit live confirmation before manual or continuous execution.

## Run Live Trading (high-risk)

1. Set real Binance API keys in `.env` (via `EXCHANGE__API_KEY` and `EXCHANGE__API_SECRET`).
2. Set `mode: live` and `testnet: false` in config.yaml.
3. Review and tighten risk limits (`max_position_pct`, `max_daily_loss_pct`,
   `max_drawdown_pct`) before enabling.
4. Enable IP whitelisting on the Binance API key. Set spot-only permissions.
   Do not enable withdrawal permissions.
5. Run: `python main.py`

No confirmation prompt is shown after startup. Real orders will be placed
immediately if the strategy generates a signal and risk limits allow it.

## Download Historical Data

Fetches OHLCV from Binance and writes to a CSV file in `data/`:

```bash
python scripts/download_history.py --symbol BTC/USDT --timeframe 1h --start 2024-01-01
```

## Run Backtest from CSV

Uses downloaded CSV file. Supports all four strategies:

```bash
python scripts/backtest.py --symbol BTC/USDT --timeframe 1h --strategy ma_crossover
```

## Run Backtest from Live Binance OHLCV

Fetches live candles from Binance via PaperExchange. Supports `ma` or `llm` strategy:

```bash
python scripts/backtest_run.py --symbol BTC/USDT --timeframe 1h --limit 500 --strategy ma
```

For LLM strategy: each candle triggers one Ollama call. Use a low `--limit` value:

```bash
python scripts/backtest_run.py --strategy llm --limit 20
```

## Run MA Parameter Grid Search

Grid search over EMA fast/slow period combinations. Fetches live Binance OHLCV.
Outputs ranked ASCII table to stdout. No file is written.

```bash
python scripts/optimize_ma.py --symbol BTC/USDT --timeframe 1h --limit 500
```

Grid: fast ∈ {5, 7, 9, 12, 15, 20}, slow ∈ {20, 25, 30, 40, 50, 60}.
Results sorted by Sharpe ratio descending. Top 10 shown by default.

## Run Tests

```bash
pytest
```

Test output and cache are written to `.pytest_tmp/` and `.pytest_cache_local/`
(both gitignored).

## Lint

```bash
ruff check .
```

## Type Check

```bash
mypy bot/
```

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| PaperExchange network error | Binance API unreachable | Check network; Binance may be rate-limiting |
| LLMSignalStrategy returns only HOLD | Ollama not running | Run `ollama serve` in a separate terminal |
| trades.db locked | Previous run still active | Stop the previous process |
| portfolio_state.json corrupted | Crash during save | Delete the file to reset paper trading balance |
| Candle validation error | Bad CSV or unexpected OHLCV format | Check timestamp, open, high, low, close, volume columns |

## LINKS

- Project Specification
- Architecture
- Project State
- Active Tasks
