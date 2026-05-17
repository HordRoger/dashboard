from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bot.core.walk_forward import WalkForwardOptimizer  # noqa: E402
from bot.exchanges.paper_exchange import PaperExchange  # noqa: E402
from bot.strategies.domain import StrategyConfig, StrategyFamily  # noqa: E402

FAST_PERIODS = [5, 7, 9, 12, 15, 20]
SLOW_PERIODS = [20, 25, 30, 40, 50, 60]
INITIAL_BALANCE_USDT = 10000.0


async def fetch_candles(symbol: str, timeframe: str, limit: int) -> list[dict]:
    exchange = PaperExchange(default_symbol=symbol)
    try:
        return await exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
    finally:
        await exchange.close()


def format_window_table(results):  # type: ignore
    lines = [
        "Window  Fast  Slow  In-Sample Sharpe  Out-of-Sample Sharpe  Return%  Drawdown%",
        "------  ----  ----  ----------------  --------------------  -------  ---------",
    ]

    for wr in results.window_results:
        lines.append(
            f"{wr.window_index:>6}  "
            f"{wr.best_fast:>4}  "
            f"{wr.best_slow:>4}  "
            f"{wr.in_sample_sharpe:>16.4f}  "
            f"{wr.out_of_sample_sharpe:>20.4f}  "
            f"{wr.out_of_sample_return:>+7.2f}  "
            f"{wr.out_of_sample_drawdown:>9.2f}"
        )

    return "\n".join(lines)


def format_summary(results):  # type: ignore
    lines = [
        "",
        "=" * 70,
        "WALK-FORWARD OPTIMIZATION SUMMARY",
        "=" * 70,
        f"Total windows: {results.num_windows}",
        f"Mean out-of-sample Sharpe ratio: {results.mean_out_of_sample_sharpe:.4f}",
        f"Median out-of-sample Sharpe ratio: {results.median_out_of_sample_sharpe:.4f}",
        f"Mean max drawdown: {results.mean_max_drawdown:.2f}%",
        f"Peak max drawdown: {results.max_drawdown_peak:.2f}%",
        f"Fraction of windows with positive return: "
        f"{results.positive_return_fraction:.2%}",
    ]

    if results.window_results:
        in_sample_sharpes = [wr.in_sample_sharpe for wr in results.window_results]
        mean_in_sample = sum(in_sample_sharpes) / len(in_sample_sharpes)
        overfitting_ratio = (
            mean_in_sample / results.mean_out_of_sample_sharpe
            if results.mean_out_of_sample_sharpe != 0
            else float("inf")
        )
        lines.append("")
        lines.append("OVERFITTING ANALYSIS:")
        lines.append(f"  Mean in-sample Sharpe: {mean_in_sample:.4f}")
        lines.append(
            f"  Mean out-of-sample Sharpe: {results.mean_out_of_sample_sharpe:.4f}"
        )
        lines.append(f"  Overfitting ratio (in/out): {overfitting_ratio:.2f}x")

        if overfitting_ratio > 3.0:
            lines.append(
                "  WARNING: High overfitting detected (ratio > 3.0x). "
                "Consider adjusting parameters."
            )
        elif overfitting_ratio > 1.5:
            lines.append(
                "  CAUTION: Moderate overfitting detected (ratio > 1.5x). "
                "Be cautious with these parameters."
            )
        else:
            lines.append("  OK: Low overfitting ratio detected.")

    lines.append("=" * 70)
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Run walk-forward optimization to detect and mitigate overfitting"
        )
    )
    parser.add_argument(
        "--symbol",
        default="BTC/USDT",
        help="Market symbol, for example BTC/USDT",
    )
    parser.add_argument(
        "--timeframe",
        default="1h",
        help="OHLCV timeframe, for example 1h",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=500,
        help="Total number of candles to fetch",
    )
    parser.add_argument(
        "--in-sample-length",
        type=int,
        default=30,
        help="In-sample window length in candles",
    )
    parser.add_argument(
        "--out-of-sample-length",
        type=int,
        default=10,
        help="Out-of-sample window length in candles",
    )
    parser.add_argument(
        "--step",
        type=int,
        default=5,
        help="Step size to advance windows in candles",
    )

    args = parser.parse_args()

    print(
        f"Fetching {args.limit} candles for {args.symbol} ({args.timeframe})...",
        flush=True,
    )
    candles = asyncio.run(fetch_candles(args.symbol, args.timeframe, args.limit))

    if not candles:
        print("ERROR: No candles fetched.", file=sys.stderr)
        sys.exit(1)

    print(
        f"Fetched {len(candles)} candles. "
        f"Starting walk-forward optimization...",
        flush=True,
    )

    config = StrategyConfig(family=StrategyFamily.TIME_SERIES_MOMENTUM)
    optimizer = WalkForwardOptimizer(
        in_sample_length=args.in_sample_length,
        out_of_sample_length=args.out_of_sample_length,
        step=args.step,
        timeframe=args.timeframe,
        initial_balance_usdt=INITIAL_BALANCE_USDT,
        strategy_config=config,
    )

    try:
        results = optimizer.run(candles, FAST_PERIODS, SLOW_PERIODS)
    except ValueError as e:
        print(f"ERROR: {e}", file=sys.stderr)
        sys.exit(1)

    print()
    print(format_window_table(results))
    print(format_summary(results))


if __name__ == "__main__":
    main()
