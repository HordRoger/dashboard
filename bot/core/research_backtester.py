from __future__ import annotations

import math
from dataclasses import dataclass

from bot.core.backtest_result import calculate_max_drawdown_pct, timeframe_to_periods_per_year
from bot.core.data_feed import candles_to_dataframe
from bot.strategies.base import SignalType, Strategy
from bot.strategies.domain import StrategyConfig


@dataclass
class ResearchBacktestResult:
    gross_return_pct: float
    net_return_pct: float
    total_fees_paid: float
    total_slippage_cost: float
    turnover_ratio: float
    max_drawdown_pct: float
    num_trades: int
    equity_curve: list[float]
    timeframe: str
    annualized_volatility_pct: float
    net_annualized_sharpe_ratio: float


class ResearchBacktester:
    def __init__(
        self,
        strategy: Strategy,
        config: StrategyConfig,
        initial_balance_usdt: float,
        timeframe: str,
    ) -> None:
        self.strategy = strategy
        self.config = config
        self.initial_balance_usdt = float(initial_balance_usdt)
        self.timeframe = timeframe

    def run(self, candles: list[dict]) -> ResearchBacktestResult:
        candle_frame = candles_to_dataframe(candles)

        fee_rate_bps = self.config.cost_assumptions.fee_rate_bps
        slippage_bps = self.config.cost_assumptions.slippage_bps
        max_position_fraction = self.config.risk_params.max_position_fraction

        # Net path state
        net_cash = self.initial_balance_usdt
        net_position = 0.0

        # Gross path state (zero fees, zero slippage — raw close prices)
        gross_cash = self.initial_balance_usdt
        gross_position = 0.0

        equity_curve: list[float] = []
        traded_notionals: list[float] = []
        total_fees_paid = 0.0
        total_slippage_cost = 0.0
        num_trades = 0

        for i, (_, candle) in enumerate(candle_frame.iterrows()):
            close = float(candle["close"])
            if close <= 0:
                raise ValueError("Candle close price must be greater than zero")

            rolling_frame = candle_frame.iloc[: i + 1].copy()
            signal = self.strategy.generate_signal(rolling_frame)

            # --- Net path ---
            if signal.action == SignalType.BUY and net_position == 0:
                buy_fill_price = close * (1.0 + slippage_bps / 10_000.0)
                budget = net_cash * max_position_fraction
                units = budget / buy_fill_price
                buy_notional = units * buy_fill_price  # == budget exactly
                fee = fee_rate_bps / 10_000.0 * buy_notional
                slip_cost = units * (buy_fill_price - close)

                net_cash -= buy_notional + fee
                net_position = units
                total_fees_paid += fee
                total_slippage_cost += slip_cost
                traded_notionals.append(buy_notional)
                num_trades += 1

            elif signal.action == SignalType.SELL and net_position > 0:
                sell_fill_price = close * (1.0 - slippage_bps / 10_000.0)
                units = net_position
                sell_notional = units * sell_fill_price
                fee = fee_rate_bps / 10_000.0 * sell_notional
                slip_cost = units * (close - sell_fill_price)

                net_cash += sell_notional - fee
                net_position = 0.0
                total_fees_paid += fee
                total_slippage_cost += slip_cost
                traded_notionals.append(sell_notional)
                num_trades += 1

            # --- Gross path (same signal, no fees/slippage) ---
            if signal.action == SignalType.BUY and gross_position == 0:
                budget = gross_cash * max_position_fraction
                units_gross = budget / close
                gross_cash -= budget
                gross_position = units_gross
            elif signal.action == SignalType.SELL and gross_position > 0:
                proceeds = gross_position * close
                gross_cash += proceeds
                gross_position = 0.0

            equity_curve.append(net_cash + net_position * close)

        # Final equity values
        last_close = float(candle_frame.iloc[-1]["close"]) if not candle_frame.empty else 0.0
        net_final_equity = net_cash + net_position * last_close
        gross_final_equity = gross_cash + gross_position * last_close

        net_return_pct = (
            (net_final_equity - self.initial_balance_usdt) / self.initial_balance_usdt * 100.0
            if self.initial_balance_usdt != 0
            else 0.0
        )
        gross_return_pct = (
            (gross_final_equity - self.initial_balance_usdt) / self.initial_balance_usdt * 100.0
            if self.initial_balance_usdt != 0
            else 0.0
        )

        # Turnover ratio
        if equity_curve and sum(equity_curve) / len(equity_curve) != 0:
            mean_equity = sum(equity_curve) / len(equity_curve)
            turnover_ratio = sum(abs(n) for n in traded_notionals) / mean_equity
        else:
            turnover_ratio = 0.0

        # Max drawdown
        max_drawdown_pct = calculate_max_drawdown_pct(equity_curve)

        # Annualized volatility and net annualized Sharpe ratio
        periods_per_year = timeframe_to_periods_per_year(self.timeframe)
        returns = [
            (equity_curve[i] - equity_curve[i - 1]) / equity_curve[i - 1]
            for i in range(1, len(equity_curve))
            if equity_curve[i - 1] != 0
        ]
        if len(returns) < 2:
            annualized_volatility_pct = 0.0
            net_annualized_sharpe_ratio = 0.0
        else:
            mean_r = sum(returns) / len(returns)
            variance = sum((r - mean_r) ** 2 for r in returns) / len(returns)
            annualized_volatility_pct = (
                math.sqrt(variance) * math.sqrt(periods_per_year) * 100.0
            )

            # Compute net annualized Sharpe ratio
            # Formula: (return / volatility) * sqrt(periods_per_year)
            # Both net_return_pct and annualized_volatility_pct are percentages
            if annualized_volatility_pct == 0.0:
                net_annualized_sharpe_ratio = 0.0
            else:
                net_annualized_sharpe_ratio = (
                    (net_return_pct / 100.0)
                    / (annualized_volatility_pct / 100.0)
                    * math.sqrt(periods_per_year)
                )

        return ResearchBacktestResult(
            gross_return_pct=gross_return_pct,
            net_return_pct=net_return_pct,
            total_fees_paid=total_fees_paid,
            total_slippage_cost=total_slippage_cost,
            turnover_ratio=turnover_ratio,
            max_drawdown_pct=max_drawdown_pct,
            num_trades=num_trades,
            equity_curve=equity_curve,
            timeframe=self.timeframe,
            annualized_volatility_pct=annualized_volatility_pct,
            net_annualized_sharpe_ratio=net_annualized_sharpe_ratio,
        )
