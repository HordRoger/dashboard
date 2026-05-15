# Codex Implementation Prompt

## Task ID

TASK-005 (implements feature-level T002 from ACTIVE-TASKS.md)

## Objective

Create `docs/deploy.md` -- the deployment and operations runbook for trading-bot.
This is a NEW documentation file only. No existing file may be modified.

## Acceptance Criteria

- `docs/deploy.md` exists and is a well-structured Markdown file.
- Section: **Warning** -- live trading risk note (style matches docs/setup.md Warning block).
- Section: **Prerequisites** -- Ubuntu 22.04 LTS+, Docker Engine 24+, Docker Compose
  plugin, git, network access to Binance public API, Binance API keys (live mode only).
- Section: **Clone and configure** -- git clone command, cd, creating .env.
- Section: **Environment variables** -- table: Variable | Required | Notes; covers
  BINANCE_API_KEY, BINANCE_API_SECRET, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID,
  MODE (optional env override), TESTNET (optional env override).
- Section: **docker-compose.yml** -- complete, copy-paste-ready yaml code block with:
  `build: .`, `restart: unless-stopped`, `env_file: [.env]`, bind mounts for
  `trades.db` and `portfolio_state.json`, logging driver json-file with max-size/max-file.
- Section: **Start** -- `docker compose build` then `docker compose up -d` then
  `docker compose ps` to verify.
- Section: **Stop** -- `docker compose down`.
- Section: **Update** -- `git pull` then `docker compose build` then `docker compose up -d`.
- Section: **Rollback** -- `git checkout <tag-or-commit>` then rebuild + restart.
- Section: **Logging** -- `docker compose logs -f` and `--tail` variants; note on
  json-file log rotation.
- Section: **Emergency shutdown** -- `docker compose down`; note that in-flight orders
  are NOT cancelled; instruct to cancel open orders manually via Binance UI if in live mode.
- Section: **Live mode opt-in** -- numbered step-by-step procedure:
  1. Satisfy all five D011 readiness gates (backtest Sharpe >= 1.0, 30 days paper,
     risk gates, operations gates, manual approval).
  2. Set BINANCE_API_KEY and BINANCE_API_SECRET in .env (real credentials).
  3. Set MODE=live in .env (overrides config.yaml).
  4. Set TESTNET=false in .env or set live_trading.testnet: false in config.yaml.
  5. Review and tighten risk limits in config.yaml.
  6. Enable IP whitelisting on Binance API key; spot-only permissions; no withdrawal.
  7. Record operator approval in project memory before restarting.
  8. Rebuild and restart: `docker compose build && docker compose up -d`.
  9. Monitor logs immediately.
  Must include bold warning: backtest-only results are never sufficient for live mode.
- No BOM. Plain ASCII prose (use -> not unicode arrows, use -- not em-dashes).
- Style consistent with docs/setup.md: Warning block, ATX headers (##), fenced code
  blocks with language hints, tables where appropriate.
- No existing file is modified.
- No commit. No push.

## Source Feature

T002 (ACTIVE-TASKS.md NEXT) -- feature.md, D009 (Docker on Ubuntu VPS), D011 Gate 4.

## Context

- Project root: `C:\Users\paolo\WORKSPACCIO\PROJECTS\trading-bot`
- Dockerfile exists (python:3.12-slim, non-root user `trader`, CMD python main.py)
- No docker-compose.yml exists yet
- Config loading priority: env vars > .env > config.yaml
- Paper mode (default): no real orders, no API keys required
- Live mode: requires API keys AND explicit operator opt-in per D011

## Reference: docker-compose.yml example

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

Note to include in runbook: config.yaml is baked into the image at build time.
To override settings at runtime use env vars in .env (MODE=live, TESTNET=false, etc.).

## Files You MAY Create

- `docs/deploy.md` (new file -- the only output)

## Files You MUST NOT Modify

- Any existing file: `bot/`, `tests/`, `scripts/`, `docs/architecture.md`,
  `docs/setup.md`, `workflow/`, `feature.md`, `CLAUDE.md`, `config.yaml`,
  `.env`, `.env.example`, `.gitignore`, `.github/`, `Dockerfile`, `.dockerignore`,
  `main.py`, `requirements*.txt`, `mypy.ini`, or any other existing file.

## Constraints

- Create `docs/deploy.md` only. Do not create any other file.
- Do not commit. Do not push.
- No behavior change to the codebase (documentation only).

## Required Checks

1. Verify `docs/deploy.md` does not already exist before creating it.
2. Create `docs/deploy.md`.
3. Read it back and confirm it can be parsed.
4. Run `git status --short` -- confirm only `docs/deploy.md` appears as untracked/new.

## Final Output

Report back:
- File: docs/deploy.md
- Lines: <count>
- git status confirms only docs/deploy.md is new
- No other file modified
