from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from typing import Any

from bot.core.research_backtester import ResearchBacktester, ResearchBacktestResult
from bot.strategies.domain import StrategyConfig, StrategyFamily
from bot.strategies.ma_crossover import MACrossoverStrategy


@dataclass
class WindowResult:
    window_index: int
    in_sample_start: int
    in_sample_end: int
    out_of_sample_start: int
    out_of_sample_end: int
    best_fast: int
    best_slow: int
    in_sample_sharpe: float
    out_of_sample_sharpe: float
    out_of_sample_return: float
    out_of_sample_drawdown: float


@dataclass
class WalkForwardResult:
    window_results: list[WindowResult] = field(default_factory=list)
    mean_out_of_sample_sharpe: float = 0.0
    median_out_of_sample_sharpe: float = 0.0
    mean_max_drawdown: float = 0.0
    max_drawdown_peak: float = 0.0
    positive_return_fraction: float = 0.0
    num_windows: int = 0


class WalkForwardSplitter:
    def __init__(
        self,
        in_sample_length: int,
        out_of_sample_length: int,
        step: int,
    ) -> None:
        self.in_sample_length = in_sample_length
        self.out_of_sample_length = out_of_sample_length
        self.step = step

    def split(self, candles: list[dict]) -> list[tuple[list[dict], list[dict]]]:
        windows: list[tuple[list[dict], list[dict]]] = []
        total_length = len(candles)

        min_required = self.in_sample_length + self.out_of_sample_length
        if total_length < min_required:
            raise ValueError(
                f"Not enough candles ({total_length}) for walk-forward. "
                f"Minimum required: {min_required} "
                f"(in_sample={self.in_sample_length} + "
                f"out_of_sample={self.out_of_sample_length})"
            )

        start_idx = 0
        while start_idx + min_required <= total_length:
            in_sample_end = start_idx + self.in_sample_length
            out_of_sample_end = in_sample_end + self.out_of_sample_length

            in_sample = candles[start_idx:in_sample_end]
            out_of_sample = candles[in_sample_end:out_of_sample_end]

            windows.append((in_sample, out_of_sample))
            start_idx += self.step

        return windows


class WalkForwardOptimizer:
    def __init__(
        self,
        in_sample_length: int,
        out_of_sample_length: int,
        step: int,
        timeframe: str,
        initial_balance_usdt: float = 10000.0,
        strategy_config: StrategyConfig | None = None,
    ) -> None:
        self.splitter = WalkForwardSplitter(
            in_sample_length=in_sample_length,
            out_of_sample_length=out_of_sample_length,
            step=step,
        )
        self.timeframe = timeframe
        self.initial_balance_usdt = initial_balance_usdt
        self.strategy_config = strategy_config or StrategyConfig(
            family=StrategyFamily.TIME_SERIES_MOMENTUM
        )

    def run(
        self,
        candles: list[dict],
        fast_periods: list[int],
        slow_periods: list[int],
    ) -> WalkForwardResult:
        windows = self.splitter.split(candles)
        result = WalkForwardResult(num_windows=len(windows))

        for window_idx, (in_sample, out_of_sample) in enumerate(windows):
            best_params = self._optimize_in_sample(
                in_sample, fast_periods, slow_periods
            )

            in_sample_sharpe = best_params["in_sample_sharpe"]

            out_of_sample_result = self._backtest_out_of_sample(
                out_of_sample,
                best_params["fast"],
                best_params["slow"],
            )

            window_result = WindowResult(
                window_index=window_idx,
                in_sample_start=window_idx * self.splitter.step,
                in_sample_end=window_idx * self.splitter.step
                + self.splitter.in_sample_length,
                out_of_sample_start=window_idx * self.splitter.step
                + self.splitter.in_sample_length,
                out_of_sample_end=window_idx * self.splitter.step
                + self.splitter.in_sample_length
                + self.splitter.out_of_sample_length,
                best_fast=best_params["fast"],
                best_slow=best_params["slow"],
                in_sample_sharpe=in_sample_sharpe,
                out_of_sample_sharpe=out_of_sample_result.net_annualized_sharpe_ratio,
                out_of_sample_return=out_of_sample_result.net_return_pct,
                out_of_sample_drawdown=out_of_sample_result.max_drawdown_pct,
            )

            result.window_results.append(window_result)

        result = self._aggregate_results(result)
        return result

    def _optimize_in_sample(
        self,
        in_sample: list[dict],
        fast_periods: list[int],
        slow_periods: list[int],
    ) -> dict[str, Any]:
        best_params: dict[str, Any] = {
            "fast": fast_periods[0],
            "slow": slow_periods[0],
            "in_sample_sharpe": -float("inf"),
        }

        for fast in fast_periods:
            for slow in slow_periods:
                if fast >= slow:
                    continue

                strategy = MACrossoverStrategy(fast_period=fast, slow_period=slow)
                backtester = ResearchBacktester(
                    strategy=strategy,
                    config=self.strategy_config,
                    initial_balance_usdt=self.initial_balance_usdt,
                    timeframe=self.timeframe,
                )
                result = backtester.run(in_sample)

                if result.net_annualized_sharpe_ratio > best_params["in_sample_sharpe"]:
                    best_params["fast"] = fast
                    best_params["slow"] = slow
                    best_params["in_sample_sharpe"] = result.net_annualized_sharpe_ratio

        return best_params

    def _backtest_out_of_sample(
        self,
        out_of_sample: list[dict],
        fast: int,
        slow: int,
    ) -> ResearchBacktestResult:
        strategy = MACrossoverStrategy(fast_period=fast, slow_period=slow)
        backtester = ResearchBacktester(
            strategy=strategy,
            config=self.strategy_config,
            initial_balance_usdt=self.initial_balance_usdt,
            timeframe=self.timeframe,
        )
        return backtester.run(out_of_sample)

    def _aggregate_results(self, result: WalkForwardResult) -> WalkForwardResult:
        if not result.window_results:
            return result

        out_of_sample_sharpes = [wr.out_of_sample_sharpe for wr in result.window_results]
        out_of_sample_returns = [
            wr.out_of_sample_return for wr in result.window_results
        ]
        out_of_sample_drawdowns = [
            wr.out_of_sample_drawdown for wr in result.window_results
        ]

        result.mean_out_of_sample_sharpe = statistics.mean(out_of_sample_sharpes)
        result.median_out_of_sample_sharpe = statistics.median(out_of_sample_sharpes)
        result.mean_max_drawdown = statistics.mean(out_of_sample_drawdowns)
        result.max_drawdown_peak = max(out_of_sample_drawdowns)

        positive_count = sum(1 for r in out_of_sample_returns if r > 0)
        result.positive_return_fraction = positive_count / len(result.window_results)

        return result
