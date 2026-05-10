from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from bot.core.backtest_result import BacktestResult
from bot.core.backtester import Backtester
from bot.core.data_feed import REQUIRED_COLUMNS
from bot.strategies.base import Strategy
from bot.strategies.llm_signal import LLMSignalStrategy
from bot.strategies.ma_crossover import MACrossoverStrategy
from bot.strategies.mean_reversion import MeanReversionStrategy


def load_candles_from_csv(path: str | Path) -> list[dict[str, Any]]:
    frame = pd.read_csv(path)
    missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
    if missing:
        raise ValueError(f"Missing candle columns: {', '.join(missing)}")

    frame = frame[REQUIRED_COLUMNS].copy()
    frame["timestamp"] = pd.to_numeric(frame["timestamp"], errors="raise").astype("int64")
    for column in ["open", "high", "low", "close", "volume"]:
        frame[column] = pd.to_numeric(frame[column], errors="raise")

    return [
        {
            "timestamp": int(row["timestamp"]),
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "close": float(row["close"]),
            "volume": float(row["volume"]),
        }
        for _, row in frame.iterrows()
    ]


def build_strategy(name: str, params: dict[str, Any]) -> Strategy:
    if name == "ma_crossover":
        return MACrossoverStrategy(**params)
    if name == "llm_signal":
        return LLMSignalStrategy(**params)
    if name == "mean_reversion":
        return MeanReversionStrategy(**params)
    if name == "ensemble":
        from bot.strategies.ensemble import EnsembleStrategy
        sub_strategies_cfg = params.get("strategies", [])
        min_agreement = params.get("min_agreement", 0.5)
        sub_strategies = [
            build_strategy(cfg["name"], cfg.get("params", {}))
            for cfg in sub_strategies_cfg
        ]
        return EnsembleStrategy(strategies=sub_strategies, min_agreement=min_agreement)

    supported_strategies = "ma_crossover, llm_signal, mean_reversion, ensemble"
    raise ValueError(f"Unsupported strategy {name!r}. Supported strategies: {supported_strategies}")


def run_backtest(
    candles: list[dict[str, Any]],
    strategy: Strategy,
    initial_balance: float,
    order_fraction: float,
    timeframe: str = "1d",
) -> BacktestResult:
    return Backtester(
        strategy=strategy,
        initial_balance_usdt=initial_balance,
        order_fraction=order_fraction,
        timeframe=timeframe,
    ).run(candles)
