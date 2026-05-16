# Deployment and Operations Runbook

## Warning

This bot can place real orders on Binance if `MODE=live` is set with real API keys.
Docker deployment does not change this risk. Never enable live mode without satisfying
all D011 readiness gates. Losses from live trading are real.

## Prerequisites

- Ubuntu 22.04 LTS or later
- Docker Engine 24+: `sudo apt-get install docker-ce docker-ce-cli containerd.io`
- Docker Compose plugin: `sudo apt-get install docker-compose-plugin`
- git
- Network access to Binance public API (paper mode)
- Binance API key and secret (live mode only)

## Clone and Configure

```bash
git clone <repo-url> trading-bot
cd trading-bot
```

Create a `.env` file with your credentials using the double-underscore convention for
nested configuration:

```env
EXCHANGE__API_KEY=your_key_here
EXCHANGE__API_SECRET=your_secret_here
TELEGRAM__TOKEN=your_token_here    # optional
TELEGRAM__CHAT_ID=your_chat_id_here    # optional
```

The `.env` file is gitignored. Never commit it.

## Environment Variables

| Variable | Required for | Notes |
|---|---|---|
| EXCHANGE__API_KEY | live mode | Binance spot API key |
| EXCHANGE__API_SECRET | live mode | Binance spot API secret |
| TELEGRAM__TOKEN | notifications only | optional |
| TELEGRAM__CHAT_ID | notifications only | optional |
| MODE | override only | Set to `live` to override config.yaml mode setting |
| LIVE_TRADING__TESTNET | override only | Set to `false` to disable Binance testnet in live mode |

See `.env.example` for the complete list of configurable environment variables and an
explanation of the double-underscore naming convention.

## docker-compose.yml

No `docker-compose.yml` is included in the repository. Create one in the project root:

```yaml
services:
  trading-bot:
    build: .
    restart: unless-stopped
    env_file:
      - .env
    volumes:
      - ./trades.db:/app/trades.db
      - ./portfolio_state.json:/app/portfolio_state.json
    logging:
      driver: json-file
      options:
        max-size: "10m"
        max-file: "3"
```

Note: `config.yaml` is baked into the image at build time. Use env vars in `.env` to
override settings at runtime (`MODE=live`, `LIVE_TRADING__TESTNET=false`, etc.) since
env vars take priority over `config.yaml`.

## Start

```bash
docker compose build
docker compose up -d
docker compose ps   # verify the container is running
```

## Stop

```bash
docker compose down
```

## Update

```bash
git pull
docker compose build
docker compose up -d
```

## Rollback

```bash
git checkout <previous-tag-or-commit>
docker compose build
docker compose up -d
```

## Logging

```bash
docker compose logs -f trading-bot          # follow live logs
docker compose logs --tail=100 trading-bot  # last 100 lines
```

Log rotation is handled by the `json-file` driver (max-size 10m, max 3 files).

## Emergency Shutdown

```bash
docker compose down
```

Or for an immediate kill without graceful stop:

```bash
docker kill $(docker compose ps -q trading-bot)
```

Warning: stopping the container does NOT cancel in-flight Binance orders. If in live
mode, cancel open orders manually via the Binance interface after shutdown.

## Live Mode Opt-In

**Live trading places real orders with real money. Losses are real and irreversible.
Backtest-only results are never sufficient to enable live mode.**

1. Satisfy all five D011 readiness gates: backtest (annualized Sharpe >= 1.0 net,
   max drawdown <= 20%), paper trading (>= 30 consecutive days, no critical errors),
   risk (RiskManager active), operations (this runbook + CI green), manual operator
   approval.
2. In `.env`, set real `EXCHANGE__API_KEY` and `EXCHANGE__API_SECRET`.
3. In `.env`, add `MODE=live` to override the config.yaml mode setting.
4. In `.env`, add `LIVE_TRADING__TESTNET=false` (or set `live_trading.testnet: false`
   in `config.yaml`).
5. Review and tighten risk limits in `config.yaml` (`max_position_pct`,
   `max_daily_loss_pct`, `max_drawdown_pct`).
6. On Binance: enable IP whitelisting on the API key; grant spot-only permissions;
   never enable withdrawal permissions.
7. Record operator approval in project memory (`workflow/memory/DECISIONS.md` or
   `workflow/memory/SESSION-LOG.md`) before starting.
8. Rebuild and restart: `docker compose build && docker compose up -d`
9. Monitor logs immediately: `docker compose logs -f trading-bot`
