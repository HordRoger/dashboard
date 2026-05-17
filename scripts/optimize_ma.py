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

FAST_PERIODS = [5, 7, 9, 12, 15, 20]
SLOW_PERIODS = [20, 25, 30, 40, 50, 60]
INITIAL_BALANCE_USDT = 10000.0
TOP_RESULTS = 10


async def fetch_candles(symbol: str, timeframe: str, limit: int) -> list[dict]:
    exchange = PaperExchange(default_symbol=symbol)
    try:
        return await exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
    finally:
        await exchange.close()


def run_grid_search_research(candles: list[dict]) -> list[dict[str, float | int]]:
    """Run grid search using ResearchBacktester (cost-aware)."""
    results: list[dict[str, float | int]] = []

    for fast_period in FAST_PERIODS:
        for slow_period in SLOW_PERIODS:
            if fast_period >= slow_period:
                continue

            strategy = MACrossoverStrategy(fast_period=fast_period, slow_period=slow_period)
            config = StrategyConfig(
                family=StrategyFamily.TIME_SERIES_MOMENTUM,
            )
            backtester = ResearchBacktester(
                strategy=strategy,
                config=config,
                initial_balance_usdt=INITIAL_BALANCE_USDT,
                timeframe="1h",
            )
            result = backtester.run(candles)
            results.append(
                {
                    "fast": fast_period,
                    "slow": slow_period,
                    "net_return_pct": result.net_return_pct,
                    "net_annualized_sharpe_ratio": result.net_annualized_sharpe_ratio,
                    "max_drawdown_pct": result.max_drawdown_pct,
                    "num_trades": result.num_trades,
                }
            )

    return sorted(
        results, key=lambda row: float(row["net_annualized_sharpe_ratio"]), reverse=True
    )


def run_grid_search_simple(candles: list[dict]) -> list[dict[str, float | int]]:
    """Run grid search using naive Backtester (original behavior)."""
    results: list[dict[str, float | int]] = []

    for fast_period in FAST_PERIODS:
        for slow_period in SLOW_PERIODS:
            if fast_period >= slow_period:
                continue

            strategy = MACrossoverStrategy(fast_period=fast_period, slow_period=slow_period)
            result = Backtester(strategy, initial_balance_usdt=INITIAL_BALANCE_USDT).run(candles)
            results.append(
                {
                    "fast": fast_period,
                    "slow": slow_period,
                    "total_return_pct": result.total_return_pct,
                    "sharpe_ratio": result.sharpe_ratio,
                    "max_drawdown_pct": result.max_drawdown_pct,
                    "num_trades": result.num_trades,
                }
            )

    return sorted(results, key=lambda row: float(row["sharpe_ratio"]), reverse=True)


def format_results_table_research(
    results: list[dict[str, float | int]], limit: int = TOP_RESULTS
) -> str:
    """Format research engine results (with net metrics)."""
    lines = [
        "Rank  Fast  Slow  Return%  Net Sharpe  Drawdown%  Trades",
        "----  ----  ----  -------  ----------  ---------  ------",
    ]

    for rank, row in enumerate(results[:limit], start=1):
        lines.append(
            f"{rank:>4}  "
            f"{int(row['fast']):>4}  "
            f"{int(row['slow']):>4}  "
            f"{float(row['net_return_pct']):>+7.2f}  "
            f"{float(row['net_annualized_sharpe_ratio']):>10.4f}  "
            f"{float(row['max_drawdown_pct']):>9.2f}  "
            f"{int(row['num_trades']):>6}"
        )

    return "\n".join(lines)


def format_results_table_simple(
    results: list[dict[str, float | int]], limit: int = TOP_RESULTS
) -> str:
    """Format simple engine results (original behavior)."""
    lines = [
        "Rank  Fast  Slow  Return%  Sharpe  Drawdown%  Trades",
        "----  ----  ----  -------  ------  ---------  ------",
    ]

    for rank, row in enumerate(results[:limit], start=1):
        lines.append(
            f"{rank:>4}  "
            f"{int(row['fast']):>4}  "
            f"{int(row['slow']):>4}  "
            f"{float(row['total_return_pct']):>+7.2f}  "
            f"{float(row['sharpe_ratio']):>6.2f}  "
            f"{float(row['max_drawdown_pct']):>9.2f}  "
            f"{int(row['num_trades']):>6}"
        )

    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Optimize MA crossover periods with a grid search")
    parser.add_argument("--symbol", default="BTC/USDT", help="Market symbol, for example BTC/USDT")
    parser.add_argument("--timeframe", default="1h", help="OHLCV timeframe, for example 1h")
    parser.add_argument("--limit", type=int, default=500, help="Number of candles to fetch")
    parser.add_argument(
        "--engine",
        choices=["research", "simple"],
        default="research",
        help="Backtest engine: research (cost-aware) or simple (naive)",
    )
    args = parser.parse_args()

    try:
        candles = asyncio.run(fetch_candles(args.symbol, args.timeframe, args.limit))
    except RuntimeError as exc:
        raise SystemExit(f"Error: {exc}") from exc

    if args.engine == "research":
        results = run_grid_search_research(candles)
        table = format_results_table_research(results)
    else:
        results = run_grid_search_simple(candles)
        table = format_results_table_simple(results)

    print(
        f"Grid search ({args.engine}): {len(results)} combinazioni testate su "
        f"{len(candles)} candles {args.symbol} {args.timeframe}"
    )
    print()
    print(table)


if __name__ == "__main__":
    main()
