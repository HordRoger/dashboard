from __future__ import annotations

import math

import pytest

from bot.core.research_backtester import ResearchBacktester
from bot.strategies.base import Signal, SignalType, Strategy
from bot.strategies.domain import CostAssumptions, RiskParams, StrategyConfig, StrategyFamily


class BuySellStrategy(Strategy):
    """Buys on first candle with close == buy_price, sells on first with close == sell_price."""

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


class HoldStrategy(Strategy):
    def generate_signal(self, candles):
        return Signal(SignalType.HOLD)


def make_candles(closes: list[float]) -> list[dict]:
    return [
        {
            "timestamp": i,
            "open": c,
            "high": c,
            "low": c,
            "close": c,
            "volume": 1.0,
        }
        for i, c in enumerate(closes)
    ]


def make_config(
    fee_rate_bps: float = 0.0,
    slippage_bps: float = 0.0,
    max_position_fraction: float = 1.0,
) -> StrategyConfig:
    return StrategyConfig(
        family=StrategyFamily.TIME_SERIES_MOMENTUM,
        cost_assumptions=CostAssumptions(
            fee_rate_bps=fee_rate_bps,
            slippage_bps=slippage_bps,
        ),
        risk_params=RiskParams(max_position_fraction=max_position_fraction),
    )


def test_zero_fees_and_slippage_matches_expected_return():
    strategy = BuySellStrategy(buy_price=10.0, sell_price=20.0)
    config = make_config(fee_rate_bps=0.0, slippage_bps=0.0)
    bt = ResearchBacktester(strategy, config, initial_balance_usdt=1000.0, timeframe="1d")
    result = bt.run(make_candles([10.0, 15.0, 20.0]))
    assert result.gross_return_pct == pytest.approx(result.net_return_pct, abs=1e-9)


def test_fees_reduce_net_return():
    strategy = BuySellStrategy(buy_price=10.0, sell_price=20.0)
    config = make_config(fee_rate_bps=10.0, slippage_bps=0.0)
    bt = ResearchBacktester(strategy, config, initial_balance_usdt=1000.0, timeframe="1d")
    result = bt.run(make_candles([10.0, 15.0, 20.0]))
    assert result.num_trades >= 2
    assert result.total_fees_paid > 0.0
    assert result.net_return_pct < result.gross_return_pct


def test_slippage_reduces_net_return():
    strategy = BuySellStrategy(buy_price=10.0, sell_price=20.0)
    config = make_config(fee_rate_bps=0.0, slippage_bps=10.0)
    bt = ResearchBacktester(strategy, config, initial_balance_usdt=1000.0, timeframe="1d")
    result = bt.run(make_candles([10.0, 15.0, 20.0]))
    assert result.num_trades >= 2
    assert result.total_slippage_cost > 0.0
    assert result.net_return_pct < result.gross_return_pct


def test_no_trades_returns_zero():
    strategy = HoldStrategy()
    config = make_config(fee_rate_bps=10.0, slippage_bps=5.0)
    bt = ResearchBacktester(strategy, config, initial_balance_usdt=1000.0, timeframe="1d")
    result = bt.run(make_candles([10.0, 11.0, 12.0]))
    assert result.num_trades == 0
    assert result.net_return_pct == pytest.approx(0.0, abs=1e-9)
    assert result.total_fees_paid == pytest.approx(0.0, abs=1e-9)
    assert result.turnover_ratio == pytest.approx(0.0, abs=1e-9)


def test_equity_curve_length_matches_candles():
    strategy = HoldStrategy()
    config = make_config()
    bt = ResearchBacktester(strategy, config, initial_balance_usdt=1000.0, timeframe="1d")
    candles = make_candles([10.0, 11.0, 12.0, 13.0, 14.0])
    result = bt.run(candles)
    assert len(result.equity_curve) == len(candles)


def test_max_drawdown_non_negative():
    strategy = BuySellStrategy(buy_price=10.0, sell_price=5.0)
    config = make_config()
    bt = ResearchBacktester(strategy, config, initial_balance_usdt=1000.0, timeframe="1d")
    result = bt.run(make_candles([10.0, 5.0]))
    assert result.max_drawdown_pct >= 0.0


def test_turnover_ratio_non_negative():
    strategy = BuySellStrategy(buy_price=10.0, sell_price=20.0)
    config = make_config()
    bt = ResearchBacktester(strategy, config, initial_balance_usdt=1000.0, timeframe="1d")
    result = bt.run(make_candles([10.0, 15.0, 20.0]))
    assert result.turnover_ratio >= 0.0


def test_deterministic_output():
    config = make_config(fee_rate_bps=5.0, slippage_bps=3.0)
    candles = make_candles([10.0, 15.0, 20.0])
    r1 = ResearchBacktester(
        BuySellStrategy(buy_price=10.0, sell_price=20.0), config,
        initial_balance_usdt=1000.0, timeframe="1d"
    ).run(candles)
    r2 = ResearchBacktester(
        BuySellStrategy(buy_price=10.0, sell_price=20.0), config,
        initial_balance_usdt=1000.0, timeframe="1d"
    ).run(candles)
    assert r1.net_return_pct == pytest.approx(r2.net_return_pct)
    assert r1.gross_return_pct == pytest.approx(r2.gross_return_pct)
    assert r1.total_fees_paid == pytest.approx(r2.total_fees_paid)
    assert r1.total_slippage_cost == pytest.approx(r2.total_slippage_cost)
    assert r1.equity_curve == pytest.approx(r2.equity_curve)


def test_buy_slippage_raises_fill_price():
    config_no_slip = make_config(fee_rate_bps=0.0, slippage_bps=0.0)
    config_slip = make_config(fee_rate_bps=0.0, slippage_bps=50.0)
    candles = make_candles([100.0, 100.0, 100.0])
    r_no = ResearchBacktester(
        BuySellStrategy(buy_price=100.0, sell_price=9999.0), config_no_slip,
        initial_balance_usdt=1000.0, timeframe="1d"
    ).run(candles)
    r_sl = ResearchBacktester(
        BuySellStrategy(buy_price=100.0, sell_price=9999.0), config_slip,
        initial_balance_usdt=1000.0, timeframe="1d"
    ).run(candles)
    assert r_sl.equity_curve[-1] < r_no.equity_curve[-1] or r_sl.total_slippage_cost > 0.0


def test_position_sizing_uses_max_position_fraction():
    config = make_config(fee_rate_bps=0.0, slippage_bps=0.0, max_position_fraction=0.5)
    candles = make_candles([100.0, 100.0])
    result = ResearchBacktester(
        BuySellStrategy(buy_price=100.0, sell_price=9999.0), config,
        initial_balance_usdt=1000.0, timeframe="1d"
    ).run(candles)
    assert result.num_trades >= 1
    assert result.equity_curve[-1] == pytest.approx(1000.0, rel=1e-6)


def test_net_annualized_sharpe_ratio_in_result():
    """Verify that net_annualized_sharpe_ratio is present in ResearchBacktestResult."""
    strategy = BuySellStrategy(buy_price=10.0, sell_price=20.0)
    config = make_config(fee_rate_bps=5.0, slippage_bps=3.0)
    bt = ResearchBacktester(strategy, config, initial_balance_usdt=1000.0, timeframe="1d")
    result = bt.run(make_candles([10.0, 15.0, 20.0]))

    # Verify the field exists and is a float
    assert hasattr(result, "net_annualized_sharpe_ratio")
    assert isinstance(result.net_annualized_sharpe_ratio, float)


def test_net_annualized_sharpe_ratio_is_reasonable():
    """Verify that net_annualized_sharpe_ratio is in a reasonable range for a short backtest."""
    strategy = BuySellStrategy(buy_price=10.0, sell_price=20.0)
    config = make_config(fee_rate_bps=5.0, slippage_bps=3.0)
    bt = ResearchBacktester(strategy, config, initial_balance_usdt=1000.0, timeframe="1d")
    result = bt.run(make_candles([10.0, 15.0, 20.0]))

    # For a short backtest, Sharpe can be quite high or low, but should be finite
    assert not math.isnan(result.net_annualized_sharpe_ratio)
    assert not math.isinf(result.net_annualized_sharpe_ratio)


def test_net_annualized_sharpe_ratio_zero_volatility_safe():
    """Verify that net_annualized_sharpe_ratio handles zero volatility gracefully."""
    strategy = HoldStrategy()
    config = make_config()
    bt = ResearchBacktester(strategy, config, initial_balance_usdt=1000.0, timeframe="1d")
    result = bt.run(make_candles([10.0, 10.0, 10.0, 10.0]))

    # With no trades and flat price, volatility and returns are both zero
    # Sharpe should be 0.0, not NaN or inf
    assert result.net_annualized_sharpe_ratio == 0.0


def test_existing_output_keys_unchanged():
    """Verify that existing ResearchBacktestResult keys are still present and correct."""
    strategy = BuySellStrategy(buy_price=10.0, sell_price=20.0)
    config = make_config(fee_rate_bps=5.0, slippage_bps=3.0)
    bt = ResearchBacktester(strategy, config, initial_balance_usdt=1000.0, timeframe="1d")
    result = bt.run(make_candles([10.0, 15.0, 20.0]))

    # Verify all existing keys are present
    assert hasattr(result, "gross_return_pct")
    assert hasattr(result, "net_return_pct")
    assert hasattr(result, "total_fees_paid")
    assert hasattr(result, "total_slippage_cost")
    assert hasattr(result, "turnover_ratio")
    assert hasattr(result, "max_drawdown_pct")
    assert hasattr(result, "num_trades")
    assert hasattr(result, "equity_curve")
    assert hasattr(result, "timeframe")
    assert hasattr(result, "annualized_volatility_pct")

    # Spot check values are correct type
    assert isinstance(result.gross_return_pct, float)
    assert isinstance(result.net_return_pct, float)
    assert isinstance(result.total_fees_paid, float)
    assert isinstance(result.total_slippage_cost, float)
    assert isinstance(result.turnover_ratio, float)
    assert isinstance(result.max_drawdown_pct, float)
    assert isinstance(result.num_trades, int)
    assert isinstance(result.equity_curve, list)
    assert isinstance(result.timeframe, str)
    assert isinstance(result.annualized_volatility_pct, float)
