from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class BacktestResult:
    trades: list[dict]
    equity_curve: list[float]
    final_balance_usdt: float
    final_position: float
    total_return_pct: float
    num_trades: int
    sharpe_ratio: float
    max_drawdown_pct: float
    timeframe: str = "1d"

    def summary(self) -> str:
        final_value = self.equity_curve[-1] if self.equity_curve else self.final_balance_usdt
        lines = [
            "Backtest Summary",
            "----------------",
            f"Final portfolio value: {final_value:.2f} USDT",
            f"Final balance: {self.final_balance_usdt:.2f} USDT",
            f"Final position: {self.final_position:.8f}",
            f"Total return: {self.total_return_pct:.2f}%",
            f"Number of trades: {self.num_trades}",
            f"Sharpe ratio: {self.sharpe_ratio:.4f}",
            f"Max drawdown: {self.max_drawdown_pct:.2f}%",
        ]
        return "\n".join(lines)


_TIMEFRAME_PERIODS_PER_YEAR: dict[str, int] = {
    "1d": 252,
    "1h": 252 * 24,   # 6048
    "4h": 252 * 6,    # 1512
    "15m": 252 * 96,  # 24192
}


def timeframe_to_periods_per_year(timeframe: str) -> int:
    try:
        return _TIMEFRAME_PERIODS_PER_YEAR[timeframe]
    except KeyError:
        supported = ", ".join(sorted(_TIMEFRAME_PERIODS_PER_YEAR))
        raise ValueError(
            f"Unsupported timeframe {timeframe!r}. Supported: {supported}"
        )


def calculate_total_return_pct(equity_curve: list[float]) -> float:
    if len(equity_curve) < 2 or equity_curve[0] == 0:
        return 0.0
    return (equity_curve[-1] - equity_curve[0]) / equity_curve[0] * 100.0


def calculate_sharpe_ratio(equity_curve: list[float], periods_per_year: int = 252) -> float:
    returns: list[float] = []
    for previous, current in zip(equity_curve, equity_curve[1:]):
        if previous == 0:
            continue
        returns.append((current - previous) / previous)

    if not returns:
        return 0.0

    mean_return = sum(returns) / len(returns)
    variance = sum((value - mean_return) ** 2 for value in returns) / len(returns)
    std_return = math.sqrt(variance)
    if std_return == 0:
        return 0.0

    return mean_return / std_return * math.sqrt(float(periods_per_year))


def calculate_max_drawdown_pct(equity_curve: list[float]) -> float:
    if not equity_curve:
        return 0.0

    peak = equity_curve[0]
    max_drawdown = 0.0
    for value in equity_curve:
        peak = max(peak, value)
        if peak <= 0:
            continue
        drawdown = (peak - value) / peak * 100.0
        max_drawdown = max(max_drawdown, drawdown)

    return max_drawdown
