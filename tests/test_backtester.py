import pytest

from bot.core.backtester import Backtester
from bot.strategies.base import Signal, SignalType, Strategy


class CloseTriggerStrategy(Strategy):
    def __init__(self, buy_price: float, sell_price: float) -> None:
        self.buy_price = buy_price
        self.sell_price = sell_price

    def generate_signal(self, candles):
        close = float(candles.iloc[-1]["close"])
        if close == self.buy_price:
            return Signal(SignalType.BUY)
        if close == self.sell_price:
            return Signal(SignalType.SELL)
        return Signal(SignalType.HOLD)


def make_candles(closes):
    return [
        {
            "timestamp": index,
            "open": close,
            "high": close,
            "low": close,
            "close": close,
            "volume": 1.0,
        }
        for index, close in enumerate(closes)
    ]


def test_backtest_no_trades():
    strategy = CloseTriggerStrategy(buy_price=11.0, sell_price=9.0)
    backtester = Backtester(strategy, initial_balance_usdt=1000.0, order_fraction=0.50)

    result = backtester.run(make_candles([10.0, 10.0, 10.0, 10.0]))

    assert result.num_trades == 0
    assert result.trades == []
    assert result.equity_curve == [1000.0, 1000.0, 1000.0, 1000.0]
    assert result.final_balance_usdt == pytest.approx(1000.0)
    assert result.final_position == pytest.approx(0.0)


def test_backtest_buy_sell_cycle():
    strategy = CloseTriggerStrategy(buy_price=11.0, sell_price=20.0)
    backtester = Backtester(strategy, initial_balance_usdt=1000.0, order_fraction=0.50)

    result = backtester.run(make_candles([10.0, 11.0, 15.0, 20.0]))

    assert result.num_trades == 2
    assert [trade["side"] for trade in result.trades] == ["buy", "sell"]
    assert result.trades[0]["amount"] == pytest.approx(500.0 / 11.0)
    assert result.final_position == pytest.approx(0.0)


def test_backtest_metrics():
    strategy = CloseTriggerStrategy(buy_price=10.0, sell_price=20.0)
    backtester = Backtester(strategy, initial_balance_usdt=1000.0, order_fraction=0.50)

    result = backtester.run(make_candles([10.0, 15.0, 20.0]))

    assert result.num_trades == 2
    assert result.total_return_pct == pytest.approx(50.0)
    assert result.final_balance_usdt == pytest.approx(1500.0)


def test_backtest_max_drawdown():
    strategy = CloseTriggerStrategy(buy_price=10.0, sell_price=5.0)
    backtester = Backtester(strategy, initial_balance_usdt=1000.0, order_fraction=0.50)

    result = backtester.run(make_candles([10.0, 5.0]))

    assert result.max_drawdown_pct >= 0.0


def test_sharpe_ratio_1h_annualization():
    """1h Sharpe must differ from 1d Sharpe for the same equity curve."""
    import math

    from bot.core.backtest_result import calculate_sharpe_ratio, timeframe_to_periods_per_year

    equity = [1000.0, 1010.0, 995.0, 1020.0, 1015.0, 1030.0]

    periods_1d = timeframe_to_periods_per_year("1d")
    periods_1h = timeframe_to_periods_per_year("1h")

    sharpe_1d = calculate_sharpe_ratio(equity, periods_1d)
    sharpe_1h = calculate_sharpe_ratio(equity, periods_1h)

    assert sharpe_1d != sharpe_1h
    ratio = sharpe_1h / sharpe_1d
    assert ratio == pytest.approx(math.sqrt(periods_1h / periods_1d), rel=1e-6)
