# Project Lexicon

## CANONICAL_TERMS

| Term | Meaning |
|---|---|
| PROJECT_MEMORY | workflow/memory folder for this repository. |
| SOURCE_OF_TRUTH | The file with authority for a given topic. |
| ACTIVE_TASK | Currently executable task. |
| BLOCKED_TASK | Task stopped by missing input, dependency, or decision. |
| Signal | Frozen dataclass: action (SignalType), confidence [0,1], reason string, optional limit_price. |
| SignalType | Enum: BUY, SELL, HOLD. |
| TradingEngine | Main async orchestrator. Entry: bot/core/engine.py. Methods: run_once(), run_loop(). |
| Exchange | Abstract base class (ABC) in bot/exchanges/base.py. |
| PaperExchange | Simulated exchange: real Binance OHLCV, no real orders. Safe default mode. |
| BinanceExchange | Live ccxt.binance wrapper with API key auth and exponential-backoff retry. |
| Strategy | Abstract base class in bot/strategies/base.py. Returns Signal from generate_signal(DataFrame). |
| MACrossoverStrategy | EMA crossover strategy. BUY on fast/slow cross above, SELL on cross below. |
| MeanReversionStrategy | Bollinger Bands + RSI strategy. BUY at lower band oversold, SELL at upper band overbought. |
| LLMSignalStrategy | Experimental. Sends prompts to local Ollama. Non-deterministic. Not validated for live use. |
| EnsembleStrategy | Majority-vote multi-strategy wrapper. HOLD if < min_agreement fraction agrees. |
| RiskManager | Mandatory order gate in bot/risk/risk_manager.py. Enforces position, daily loss, drawdown limits. |
| Portfolio | Dataclass in bot/core/portfolio.py. Tracks cash + positions. Serialized to portfolio_state.json. |
| Backtester | Simple historical simulator. No fees or slippage. Returns BacktestResult. |
| ResearchBacktester | Cost-aware backtester. Models fee_rate_bps and slippage_bps. Returns ResearchBacktestResult. |
| BacktestResult | Output of Backtester: total_return_pct, sharpe_ratio, max_drawdown_pct, num_trades, equity_curve. |
| ResearchBacktestResult | Output of ResearchBacktester: gross/net return, fees paid, slippage cost, turnover, volatility. |
| StrategyConfig | Domain model (bot/strategies/domain.py) required by ResearchBacktester. Contains cost_assumptions and risk_params. |
| AppSettings | Root Pydantic settings class. Priority: environment variables > .env file > config.yaml defaults. |
| order_fraction | Fraction of available cash used per buy order. Set in config.yaml. |
| candle | OHLCV dict: {timestamp, open, high, low, close, volume}. |
| trades.db | SQLite database for persistent trade history. Gitignored. |
| portfolio_state.json | JSON snapshot of Portfolio for paper trading persistence between runs. Gitignored. |
| fee_rate_bps | Trading fee in basis points used by ResearchBacktester. 1 bps = 0.01%. |
| slippage_bps | Estimated slippage in basis points used by ResearchBacktester fill price calculations. |
| turnover_ratio | Total traded notional / mean equity. Measures strategy activity level. Computed by ResearchBacktester. |
| gross_return_pct | Return assuming zero fees and zero slippage. Computed by ResearchBacktester. |
| net_return_pct | Return after deducting fees and slippage. Computed by ResearchBacktester. |
| annualized_volatility_pct | Annualized standard deviation of period returns. Computed by ResearchBacktester. |

## ALIASES

| Alias | Canonical term |
|---|---|
| spec | feature.md |
| state | PROJECT-STATE.md |
| tasks | ACTIVE-TASKS.md |
| simple backtester | Backtester |
| research backtester | ResearchBacktester |
| grid search | scripts/optimize_ma.py |
| live backtest | scripts/backtest_run.py |
| csv backtest | scripts/backtest.py |

## LINKS

- [[feature.md|Project Specification]]
- [[docs/architecture.md|Architecture]]
- [[docs/setup.md|Setup Guide]]
- [[workflow/memory/DECISIONS.md|Decisions]]
