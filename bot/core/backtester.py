from __future__ import annotations

from typing import Any, cast

from bot.core.backtest_result import (
    BacktestResult,
    calculate_max_drawdown_pct,
    calculate_sharpe_ratio,
    calculate_total_return_pct,
    timeframe_to_periods_per_year,
)
from bot.core.data_feed import candles_to_dataframe
from bot.strategies.base import SignalType, Strategy


class Backtester:
    def __init__(
        self,
        strategy: Strategy,
        initial_balance_usdt: float = 10000.0,
        order_fraction: float = 0.10,
        timeframe: str = "1d",
    ) -> None:
        self.strategy = strategy
        self.initial_balance_usdt = float(initial_balance_usdt)
        self.order_fraction = float(order_fraction)
        self.timeframe = timeframe

    def run(self, candles: list[dict]) -> BacktestResult:
        candle_frame = candles_to_dataframe(candles)
        balance_usdt = self.initial_balance_usdt
        position = 0.0
        trades: list[dict[str, Any]] = []
        equity_curve: list[float] = []

        for index, candle in candle_frame.iterrows():
            rolling_frame = candle_frame.iloc[: cast(int, index) + 1].copy()
            signal = self.strategy.generate_signal(rolling_frame)
            price = float(candle["close"])
            if price <= 0:
                raise ValueError("Candle close price must be greater than zero")

            if signal.action == SignalType.BUY and position <= 0:
                budget = balance_usdt * self.order_fraction
                if budget > 0:
                    amount = budget / price
                    balance_usdt -= budget
                    position += amount
                    trades.append(
                        self._trade_dict(
                            timestamp=candle["timestamp"],
                            side="buy",
                            price=price,
                            amount=amount,
                            cost=budget,
                            balance_usdt=balance_usdt,
                            position=position,
                        )
                    )
            elif signal.action == SignalType.SELL and position > 0:
                amount = position
                cost = amount * price
                balance_usdt += cost
                position = 0.0
                trades.append(
                    self._trade_dict(
                        timestamp=candle["timestamp"],
                        side="sell",
                        price=price,
                        amount=amount,
                        cost=cost,
                        balance_usdt=balance_usdt,
                        position=position,
                    )
                )

            equity_curve.append(balance_usdt + position * price)

        periods_per_year = timeframe_to_periods_per_year(self.timeframe)
        return BacktestResult(
            trades=trades,
            equity_curve=equity_curve,
            final_balance_usdt=balance_usdt,
            final_position=position,
            total_return_pct=calculate_total_return_pct(equity_curve),
            num_trades=len(trades),
            sharpe_ratio=calculate_sharpe_ratio(equity_curve, periods_per_year),
            max_drawdown_pct=calculate_max_drawdown_pct(equity_curve),
            timeframe=self.timeframe,
        )

    def _trade_dict(
        self,
        timestamp: Any,
        side: str,
        price: float,
        amount: float,
        cost: float,
        balance_usdt: float,
        position: float,
    ) -> dict[str, Any]:
        current_value = balance_usdt + position * price
        return {
            "ts": timestamp,
            "side": side,
            "price": price,
            "amount": amount,
            "cost": cost,
            "pnl_cumulative": current_value - self.initial_balance_usdt,
        }
