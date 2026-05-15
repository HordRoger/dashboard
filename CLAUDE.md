# Project Claude Bootstrap

## ROLE

This file is the project-level router for `trading-bot`.

Do not eagerly load project memory files unless the current task requires them.

## PROJECT_AUTHORITY_ORDER

1. Current user instruction
2. This project CLAUDE.md
3. Repository code and configuration
4. Project workflow/memory files
5. Global CLAUDE-OPS method files
6. General model knowledge

## PROJECT_RULES

- Use the smallest sufficient context.
- Do not scan the full repository unless explicitly required.
- Treat repository files as source of truth for implementation state.
- Treat workflow/memory files as project memory, not startup payload.
- Prefer official documentation for finance, security, APIs, CLI behavior, and dependencies.
- Do not commit unless the user explicitly requests it.
- Do not reset, force-push, or discard user changes.
- Before modifying files, check `git status --short`.

## ON_DEMAND_PROJECT_FILES

Read only when needed:

- `feature.md`: product scope, feature intent, and requirements.
- `workflow/memory/INDEX.md`: memory map.
- `workflow/memory/PROJECT-STATE.md`: current project state.
- `workflow/memory/ACTIVE-TASKS.md`: active/pending execution state.
- `workflow/memory/DECISIONS.md`: architectural and workflow decisions.
- `workflow/tasks/pending.md`: pending task queue (authoritative).
- `workflow/tasks/done.md`: completed task history.

## DEFAULT_SESSION_START

At session start:

1. Read this file.
2. Run `git status --short`.
3. Read only files directly relevant to the current user request.
4. If the request concerns workflow, memory, task state, review gates, or architecture, load the specific project memory file needed.

## STACK

| Component | Library / Tool | Version |
|-----------|---------------|---------|
| Language | Python | 3.12+ |
| Exchange API | ccxt | >=4.3.0 |
| Data processing | pandas | >=2.2.0 |
| Technical indicators | pandas-ta | >=0.3.14b0 |
| Configuration | pydantic + pydantic-settings | v2 |
| Async SQLite | aiosqlite | >=0.20.0 |
| LLM inference (opt.) | ollama | >=0.2.0 (local only) |
| Config format | PyYAML | >=6.0.1 |
| Test runner | pytest + pytest-asyncio | >=8.0.0 / >=0.23.0 |
| Linter | ruff | >=0.4.0 (line-length 100, E/F/W/I) |
| Type checker | mypy | >=1.10.0 |

External services: Binance (public OHLCV for paper, authenticated for live), Ollama local (llm_signal only), Telegram Bot API (optional notifications).

## COMMANDS

```bash
pip install -r requirements.txt -r requirements-dev.txt  # install all deps

python main.py                        # run bot (paper mode, config.yaml)
python main.py --once                 # single trading cycle and exit
python main.py --reset-portfolio      # wipe portfolio_state.json and restart (paper only)
python main.py --config path.yaml     # use alternate config file

python -m scripts.backtest            # backtest from CSV file
python -m scripts.backtest_run        # backtest fetching live OHLCV from Binance
python -m scripts.download_history    # download OHLCV candles to CSV
python -m scripts.optimize_ma        # MA parameter grid search (Sharpe-ranked)

pytest                                # run all tests (asyncio_mode=strict)
ruff check .                          # lint
mypy .                                # type-check
```

## ARCHITECTURE

```
main.py                          entry point — argparse, asyncio.run()
bot/config/settings.py           pydantic AppSettings (env > .env > config.yaml)
bot/core/engine.py               TradingEngine async loop
bot/exchanges/base.py            Exchange ABC
bot/exchanges/paper_exchange.py  paper trading (real OHLCV, simulated orders)
bot/exchanges/binance_exchange.py live trading via ccxt
bot/strategies/base.py           Strategy ABC + Signal frozen dataclass
bot/strategies/ma_crossover.py   EMA crossover (default strategy)
bot/strategies/mean_reversion.py Bollinger Bands + RSI
bot/strategies/llm_signal.py     Ollama LLM signal [experimental]
bot/strategies/ensemble.py       majority vote combiner
bot/indicators/technical.py      EMA, RSI, MACD, Bollinger Bands
bot/core/portfolio.py            Portfolio dataclass → portfolio_state.json
bot/risk/risk_manager.py         mandatory order gate (live mode)
bot/persistence/trade_logger.py  trades.db via aiosqlite
bot/core/backtester.py           simple backtester (no cost modeling)
bot/core/research_backtester.py  cost-aware backtester (canonical for perf metrics)
scripts/                         standalone entry points for backtest, download, optimize
```

## GOTCHAS

- **Live trading requires explicit opt-in**: `mode: live` in config.yaml AND real API keys in .env. Paper mode is the safe default and requires no credentials.
- **Config precedence**: env vars > .env > config.yaml. API keys in .env override config.yaml (which has empty string placeholders — safe to commit).
- **asyncio_mode = strict** (pytest.ini): all async tests must use `@pytest.mark.asyncio` explicitly. pytest-asyncio will not infer it.
- **ResearchBacktester is the canonical performance instrument**: Backtester and ResearchBacktester have incomparable outputs. Use ResearchBacktester (net Sharpe, net drawdown) for live readiness evaluation. Live trading requires Sharpe >= 1.0 net (D010, D011).
- **RiskManager is a mandatory gate**: failed orders are dropped immediately — not queued, not retried. Strategies cannot bypass it.
- **LLM strategy is non-reproducible**: each candle triggers one Ollama call; backtests are not reproducible across runs. Use `--limit` low for backtest runs. Do not use in live trading without validation.
- **portfolio_state.json and trades.db are gitignored and persist between runs**: use `--reset-portfolio` to wipe paper state. Do not commit these files.
- **Paper fills use close price**: live fills differ due to slippage and partial fills. Paper results are not a guarantee of live performance.
- **CI pipeline** in `.github/workflows/ci.yml` runs ruff + mypy + pytest in parallel then builds Docker image (no registry push). Ruff and mypy must pass cleanly before CI is green.

## SESSION_CLOSE_CONTRACT

Before ending substantial work, propose updates to:

- `workflow/memory/PROJECT-STATE.md`
- `workflow/memory/ACTIVE-TASKS.md`
- `workflow/memory/DECISIONS.md`
- `workflow/memory/SESSION-LOG.md`

## CODING_OPERATION

Before implementation:

1. Inspect the smallest relevant code area.
2. Identify the intended change.
3. Modify only necessary files.
4. Run targeted checks when practical.
5. Report changed files and verification result.

## MEMORY_OPERATION

When updating project memory:

1. Update only the specific memory file required.
2. Keep entries concise.
3. Prefer append-only history for decisions and completed work.
4. Keep startup/bootstrap files short.
