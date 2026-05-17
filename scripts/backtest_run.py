from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bot.core.backtester import Backtester  # noqa: E402
from bot.core.research_backtester import ResearchBacktester  # noqa: E402
from bot.exchanges.paper_exchange import PaperExchange  # noqa: E402
from bot.strategies.domain import StrategyConfig, StrategyFamily  # noqa: E402
from bot.strategies.ma_crossover import MACrossoverStrategy  # noqa: E402


async def fetch_candles(symbol: str, timeframe: str, limit: int) -> list[dict]:
    exchange = PaperExchange(default_symbol=symbol)
    try:
        return await exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
    finally:
        await exchange.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run an offline backtest on Binance OHLCV candles")
    parser.add_argument("--symbol", default="BTC/USDT", help="Market symbol, for example BTC/USDT")
    parser.add_argument("--timeframe", default="1h", help="OHLCV timeframe, for example 1h")
    parser.add_argument("--limit", type=int, default=500, help="Number of candles to fetch")
    parser.add_argument(
        "--initial-balance", type=float, default=10000.0, help="Initial USDT balance"
    )
    parser.add_argument(
        "--order-fraction",
        type=float,
        default=0.10,
        help="Fraction of cash used on each buy",
    )
    parser.add_argument("--strategy", choices=["ma", "llm"], default="ma", help="Strategy to run")
    parser.add_argument("--fast", type=int, default=9, help="Fast EMA period for MA crossover")
    parser.add_argument("--slow", type=int, default=21, help="Slow EMA period for MA crossover")
    parser.add_argument(
        "--llm-model",
        default="qwen35-9b-q4-32k",
        help="Ollama model for LLM signal strategy",
    )
    parser.add_argument(
        "--engine",
        choices=["research", "simple"],
        default="research",
        help="Backtest engine: research (cost-aware) or simple (naive)",
    )
    args = parser.parse_args()

    candles = asyncio.run(fetch_candles(args.symbol, args.timeframe, args.limit))
    if args.strategy == "ma":
        strategy = MACrossoverStrategy(fast_period=args.fast, slow_period=args.slow)
    else:
        from bot.strategies.llm_signal import LLMSignalStrategy

        print("LLM backtest: ogni candle richiede 1 chiamata Ollama. Usa --limit basso.")
        strategy = LLMSignalStrategy(model=args.llm_model)

    if args.engine == "research":
        # Build a StrategyConfig for ResearchBacktester
        config = StrategyConfig(
            family=StrategyFamily.TIME_SERIES_MOMENTUM,
        )
        backtester = ResearchBacktester(
            strategy=strategy,
            config=config,
            initial_balance_usdt=args.initial_balance,
            timeframe=args.timeframe,
        )
        result = backtester.run(candles)
        print(f"Gross Return: {result.gross_return_pct:.2f}%")
        print(f"Net Return: {result.net_return_pct:.2f}%")
        print(f"Total Fees Paid: {result.total_fees_paid:.2f} USDT")
        print(f"Total Slippage Cost: {result.total_slippage_cost:.2f} USDT")
        print(f"Turnover Ratio: {result.turnover_ratio:.4f}")
        print(f"Max Drawdown: {result.max_drawdown_pct:.2f}%")
        print(f"Annualized Volatility: {result.annualized_volatility_pct:.2f}%")
        print(f"Net Annualized Sharpe Ratio: {result.net_annualized_sharpe_ratio:.4f}")
        print(f"Number of Trades: {result.num_trades}")
    else:
        # Simple engine (original naive backtester)
        backtester = Backtester(
            strategy=strategy,
            initial_balance_usdt=args.initial_balance,
            order_fraction=args.order_fraction,
            timeframe=args.timeframe,
        )
        result = backtester.run(candles)
        print(result.summary())


if __name__ == "__main__":
    main()
