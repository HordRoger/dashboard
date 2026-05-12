# Project Decisions

## DECISION_FORMAT

### D000 - Decision title

Date: YYYY-MM-DD
Status: proposed | accepted | deprecated | superseded

Context:
Explain the context.

Decision:
State the decision.

Consequences:
- Positive consequence
- Negative consequence

Links:
- Related files or tasks

## ACCEPTED_DECISIONS

### D001 - Exchange abstraction via ABC

Date: 2026-05-10
Status: accepted

Context:
The system must support both paper trading (simulated orders) and live trading (real Binance
orders) without changing the engine logic.

Decision:
Define Exchange as an abstract base class with fetch_ohlcv(), create_order(), get_balance(),
and cancel_order(). PaperExchange and BinanceExchange are concrete implementations that are
strict substitutes at the engine interface.

Consequences:
- TradingEngine is exchange-agnostic - switching between paper and live requires only
  a config change, not a code change.
- Adding a new exchange requires only a new Exchange subclass.
- Test suites can mock Exchange without touching engine logic.

Links:
- bot/exchanges/base.py
- bot/exchanges/paper_exchange.py
- bot/exchanges/binance_exchange.py

---

### D002 - Strategy abstraction via ABC returning frozen Signal

Date: 2026-05-10
Status: accepted

Context:
Multiple strategy types (EMA crossover, mean reversion, LLM, ensemble) must share a
common interface with TradingEngine and with EnsembleStrategy.

Decision:
Define Strategy as an ABC with generate_signal(candles: DataFrame) -> Signal. Signal is
a frozen dataclass: action (SignalType enum), confidence float [0, 1], reason string,
optional limit_price. Frozen prevents mutation after generation.

Consequences:
- All strategies are interchangeable in the engine and within the ensemble.
- Signal immutability prevents accidental state corruption in multi-strategy paths.
- New strategies require only a new Strategy subclass.

Links:
- bot/strategies/base.py
- bot/strategies/ensemble.py

---

### D003 - Async-first design (asyncio + aiosqlite)

Date: 2026-05-10
Status: accepted

Context:
Exchange API calls and database writes are I/O-bound. Blocking calls would stall the
trading loop during network delays.

Decision:
Use asyncio throughout. Exchange clients use ccxt async interface. Database writes use
aiosqlite. TradingEngine runs in an async event loop. Script entry points use
asyncio.run() at the top level.

Consequences:
- Non-blocking I/O throughout the trading loop.
- Test suite requires pytest-asyncio with asyncio_mode = strict (enforced in pytest.ini).
- Synchronous callers must use asyncio.run() - mixing sync and async is not supported.

Links:
- bot/core/engine.py
- bot/persistence/trade_logger.py
- pytest.ini

---

### D004 - LLM strategy is experimental and uses local Ollama only

Date: 2026-05-10
Status: accepted

Context:
An LLM-based signal strategy was implemented. The risk of external API key management
and network dependency was considered. LLM output non-determinism was also noted.

Decision:
LLMSignalStrategy communicates only with a locally running Ollama instance. No external
LLM API keys are required or used. The strategy falls back to HOLD on any LLM error.
The strategy is marked experimental in the project specification.

Consequences:
- No additional secret management for LLM inference.
- Requires Ollama running locally - increases deployment complexity.
- LLM outputs are non-deterministic: backtests are not reproducible across runs.
- The strategy has no proven statistical edge and must not be used in live trading
  without independent validation.

Links:
- bot/strategies/llm_signal.py
- [[feature.md|Project Specification]] F007

---

### D005 - RiskManager is a mandatory order gate, not advisory

Date: 2026-05-10
Status: accepted

Context:
Risk limits must be enforced on every order regardless of which strategy generated
the signal. Relying on strategy authors to self-enforce limits is insufficient.

Decision:
TradingEngine calls RiskManager.check_order() before every order. Orders that fail the
check are dropped immediately - not queued, not retried, not logged as executed. The
risk manager cannot be bypassed by any strategy.

Consequences:
- Risk constraints are guaranteed regardless of strategy behavior.
- Strategies have no mechanism to override or disable the risk gate.
- The risk limits are configured once in config.yaml (live_trading section) and apply
  uniformly to all strategies.

Links:
- bot/risk/risk_manager.py
- bot/core/engine.py
- config.yaml (live_trading.max_position_pct, max_daily_loss_pct, max_drawdown_pct)

---

### D006 - API keys via environment variables only

Date: 2026-05-10
Status: accepted

Context:
Binance API keys and Telegram tokens must never be committed to the repository.
A mechanism is needed to load secrets at runtime without hardcoding them.

Decision:
AppSettings uses a custom Pydantic source chain: environment variables override .env
file override config.yaml defaults. config.yaml contains empty string placeholders and
is safe to commit. .gitignore blocks .env and all .env.* variants.

Consequences:
- No secrets can be committed via config.yaml.
- Deployment requires environment variables or a .env file to be configured before
  running.
- config.yaml documents the expected structure without exposing real values.

Links:
- bot/config/settings.py
- .env (template, gitignored)
- .gitignore

---

### D007 - Paper trading uses real Binance OHLCV

Date: 2026-05-10
Status: accepted

Context:
Paper trading must reflect real market conditions to be meaningful for strategy
validation. Using synthetic or fixed prices would make paper results unreliable.

Decision:
PaperExchange fetches real OHLCV from Binance via ccxt public API (no authentication
required). Orders are simulated in memory at close price. No real orders are placed.
Portfolio state is tracked identically to live mode.

Consequences:
- Paper trading requires network access to Binance public API.
- Simulated fills use close price - real live fills may differ due to slippage and
  partial fills. Paper results are not a guarantee of live performance.
- PaperExchange and BinanceExchange are strict substitutes at the Exchange ABC interface.

Links:
- bot/exchanges/paper_exchange.py

---

### D008 - Dual-path backtesting: simple (Backtester) and research (ResearchBacktester)

Date: 2026-05-10
Status: accepted

Context:
Two levels of backtest fidelity are needed: quick simulation for parameter exploration,
and cost-aware analysis for research-grade evaluation.

Decision:
Maintain two separate backtester classes with distinct interfaces and result types.

Backtester (bot/core/backtester.py):
- Inputs: strategy, initial_balance_usdt, order_fraction.
- No fees, no slippage.
- Returns BacktestResult: total_return_pct, sharpe_ratio, max_drawdown_pct, num_trades,
  equity_curve, final_balance, final_position.
- Used by: scripts/backtest.py, scripts/backtest_run.py, scripts/optimize_ma.py.

ResearchBacktester (bot/core/research_backtester.py):
- Inputs: strategy, StrategyConfig (fee_rate_bps, slippage_bps, max_position_fraction),
  initial_balance_usdt, timeframe.
- Tracks dual paths: gross (no costs) and net (with costs applied to fill prices).
- Returns ResearchBacktestResult: gross_return_pct, net_return_pct, total_fees_paid,
  total_slippage_cost, turnover_ratio, max_drawdown_pct, num_trades, equity_curve,
  annualized_volatility_pct.

Consequences:
- Simple backtester is fast and suited for parameter search (optimize_ma.py).
- Research backtester provides more realistic cost modeling but requires domain config
  objects (StrategyConfig from bot/strategies/domain.py).
- Results are not directly comparable - different metrics, different configuration surfaces.
- Backtesting with either class is not a guarantee of live performance.

Links:
- bot/core/backtester.py
- bot/core/research_backtester.py
- bot/core/backtest_result.py
- bot/strategies/domain.py
- scripts/optimize_ma.py

---

### D009 - Docker on Ubuntu VPS as deployment target

Date: 2026-05-12
Status: accepted

Context:
Live trading requires a persistent long-lived service process. The deployment target was
undefined (Q6). T001 (CI/CD pipeline) and T002 (deployment runbook) could not be
specified without knowing the target environment.

Decision:
Deploy the trading bot as a Docker container (or Docker Compose service) on a generic
Ubuntu VPS. Configuration is injected via environment variables at runtime. API keys are
never committed and are always injected through the runtime environment. Live trading mode
remains disabled in deployment automation until Q7 and Q8 performance thresholds are
defined and accepted.

Consequences:
- T001 and T002 are unblocked.
- Deployment is not tied to a provider-specific platform.
- Docker Compose is the preferred orchestration primitive for this project.
- Any CI/CD pipeline must produce a Docker image as its primary artifact.
- Live mode requires explicit operator opt-in after Q7 and Q8 are resolved.

Links:
- workflow/memory/ACTIVE-TASKS.md (T001, T002)
- feature.md F002
- feature.md CONSTRAINTS

---

### D010 - Minimum annualized Sharpe ratio >= 1.0 required for live trading readiness

Date: 2026-05-12
Status: accepted

Context:
No performance threshold existed to gate live trading readiness (Q7). Without a minimum
Sharpe ratio, the bot had no quantitative criteria for transitioning from paper or testnet
to live mode.

Decision:
The minimum annualized Sharpe ratio required before live trading is enabled is >= 1.0.
Measurement rules:
- Sharpe must be annualized.
- Calculation must use net returns after fees and estimated trading costs.
- Calculation must use the strategy equity curve, not raw asset returns.
- Backtest-only Sharpe is insufficient to enable live trading.
- If Sharpe is below 1.0, unavailable, invalid, or based on insufficient data,
  live trading remains disabled.
- This threshold is one readiness gate only. The complete live readiness policy
  is defined by Q8 (see T003).

Consequences:
- Q7 is resolved.
- T003 required Q8 at the time of D010; same-day D011 completed the full live trading readiness policy.
- feature.md NON_FUNCTIONAL_REQUIREMENTS Performance section updated.
- ResearchBacktester net Sharpe output is the canonical measurement instrument.

Links:
- workflow/memory/ACTIVE-TASKS.md (T003)
- feature.md NON_FUNCTIONAL_REQUIREMENTS (Performance)
- bot/core/research_backtester.py

---

### D011 - Live trading readiness is a defined 5-gate checklist

Date: 2026-05-12
Status: accepted

Context:
No policy existed for when the bot may transition from paper or testnet to live trading.
Operator judgment alone is insufficient. Q8 required a structured checklist.

Decision:
Live trading is disabled unless all five readiness gates pass. No gate may be skipped.
If any metric is unavailable, invalid, or based on insufficient data, live trading remains
disabled. If paper trading behavior diverges from backtest assumptions, live trading remains
disabled until reviewed.

Gate 1 - Backtest:
- Annualized Sharpe ratio >= 1.0 (D010).
- Max drawdown <= 20%.
- Returns are net of fees and estimated trading costs.
- Metrics are computed from the strategy equity curve.
- ResearchBacktester is the canonical measurement instrument.

Gate 2 - Paper trading:
- At least 30 consecutive days of paper trading.
- No critical runtime errors.
- No risk-manager bypass.
- No unhandled order execution failures.
- Live and paper exchange implementations remain substitutable through the Exchange ABC.

Gate 3 - Risk:
- RiskManager remains mandatory before every order.
- Live mode enforces max position size, max daily loss, and max drawdown constraints.
- Any failed risk check drops the order immediately. No queuing or retrying.

Gate 4 - Operations:
- Deployment target is Docker or Docker Compose on Ubuntu VPS (D009).
- API keys are provided only through runtime environment variables.
- CI/CD pipeline passes tests before deployment.
- Deployment runbook exists and documents start, stop, update, rollback, logging,
  and emergency shutdown procedures.

Gate 5 - Manual approval:
- Live trading requires explicit operator approval.
- Approval must be recorded in project memory before enabling live mode.
- Backtest-only results are never sufficient to enable live mode.

Consequences:
- Q8 is resolved. T003 is done.
- Live trading cannot be enabled until all five gates pass.
- CI/CD (T001) and deployment runbook (T002) are required to satisfy Gate 4.
- Paper trading run of >= 30 days must be recorded before live mode.
- Operator approval must be recorded in project memory (SESSION-LOG or DECISIONS.md).

Links:
- workflow/memory/ACTIVE-TASKS.md (T001, T002, T003)
- feature.md NON_FUNCTIONAL_REQUIREMENTS (Performance)
- feature.md F002
- feature.md F009
- bot/core/research_backtester.py
- bot/risk/risk_manager.py

## LINKS

- [[feature.md|Project Specification]]
- [[docs/architecture.md|Architecture]]
- [[workflow/memory/PROJECT-STATE.md|Project State]]
