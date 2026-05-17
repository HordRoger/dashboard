"""Tests for TrendFilterStrategy wrapper."""

import pandas as pd
import pytest

from bot.strategies.base import Signal, SignalType, Strategy
from bot.strategies.trend_filter import TrendFilterStrategy


class MockStrategy(Strategy):
    """Mock strategy that returns a fixed signal."""

    def __init__(self, signal: Signal) -> None:
        self.signal = signal

    def generate_signal(self, candles: pd.DataFrame) -> Signal:
        return self.signal


def make_htf_candles(closes):
    """Create synthetic OHLCV data with hourly timestamps."""
    timestamps = pd.date_range(start="2024-01-01", periods=len(closes), freq="h")
    return pd.DataFrame(
        {
            "open": closes,
            "high": closes,
            "low": closes,
            "close": closes,
            "volume": [1.0] * len(closes),
        },
        index=timestamps,
    )


def test_buy_passthrough_when_htf_close_above_ema():
    """BUY signal passes through when HTF close > HTF EMA (trend up)."""
    closes = list(range(40, 290))  # 250 candles to get 50+ after resampling to 4h
    candles = make_htf_candles(closes)
    wrapped_strategy = MockStrategy(Signal(SignalType.BUY, confidence=0.8))
    trend_filter = TrendFilterStrategy(wrapped_strategy, htf_timeframe="4h", htf_ema_period=50)
    signal = trend_filter.generate_signal(candles)
    assert signal.action == SignalType.BUY
    assert signal.confidence == 0.8


def test_buy_downgraded_to_hold_when_htf_close_below_ema():
    """BUY signal downgraded to HOLD when HTF close < HTF EMA (trend down)."""
    closes = list(range(290, 39, -1))  # 251 candles: 290 to 40 (descending)
    candles = make_htf_candles(closes)
    wrapped_strategy = MockStrategy(Signal(SignalType.BUY, confidence=0.8))
    trend_filter = TrendFilterStrategy(wrapped_strategy, htf_timeframe="4h", htf_ema_period=50)
    signal = trend_filter.generate_signal(candles)
    assert signal.action == SignalType.HOLD
    assert signal.confidence == 0.0
    assert signal.reason == "trend_disagree_buy"


def test_sell_passthrough_when_htf_close_below_ema():
    """SELL signal passes through when HTF close < HTF EMA (trend down)."""
    closes = list(range(290, 39, -1))  # 251 candles: 290 to 40 (descending)
    candles = make_htf_candles(closes)
    wrapped_strategy = MockStrategy(Signal(SignalType.SELL, confidence=0.75))
    trend_filter = TrendFilterStrategy(wrapped_strategy, htf_timeframe="4h", htf_ema_period=50)
    signal = trend_filter.generate_signal(candles)
    assert signal.action == SignalType.SELL
    assert signal.confidence == 0.75


def test_sell_downgraded_to_hold_when_htf_close_above_ema():
    """SELL signal downgraded to HOLD when HTF close > HTF EMA (trend up)."""
    closes = list(range(40, 290))  # 250 candles to get 50+ after resampling to 4h
    candles = make_htf_candles(closes)
    wrapped_strategy = MockStrategy(Signal(SignalType.SELL, confidence=0.7))
    trend_filter = TrendFilterStrategy(wrapped_strategy, htf_timeframe="4h", htf_ema_period=50)
    signal = trend_filter.generate_signal(candles)
    assert signal.action == SignalType.HOLD
    assert signal.confidence == 0.0
    assert signal.reason == "trend_disagree_sell"


def test_hold_passthrough_in_all_trend_conditions():
    """HOLD signal passes through unchanged in all trend conditions."""
    closes_up = list(range(40, 290))
    candles_up = make_htf_candles(closes_up)
    wrapped_strategy = MockStrategy(Signal(SignalType.HOLD, confidence=0.0))
    trend_filter = TrendFilterStrategy(wrapped_strategy, htf_timeframe="4h")
    signal_up = trend_filter.generate_signal(candles_up)
    assert signal_up.action == SignalType.HOLD
    assert signal_up.confidence == 0.0
    closes_down = list(range(290, 39, -1))
    candles_down = make_htf_candles(closes_down)
    signal_down = trend_filter.generate_signal(candles_down)
    assert signal_down.action == SignalType.HOLD
    assert signal_down.confidence == 0.0


def test_insufficient_data_returns_hold():
    """Returns HOLD when fewer than htf_ema_period candles are available."""
    closes = list(range(30))
    candles = make_htf_candles(closes)
    wrapped_strategy = MockStrategy(Signal(SignalType.BUY, confidence=0.8))
    trend_filter = TrendFilterStrategy(wrapped_strategy, htf_timeframe="4h", htf_ema_period=50)
    signal = trend_filter.generate_signal(candles)
    assert signal.action == SignalType.HOLD
    assert signal.confidence == 0.0
    assert signal.reason == "insufficient_htf_data"


def test_invalid_strategy_raises_error():
    """Raises ValueError if strategy is not a Strategy instance."""
    with pytest.raises(ValueError, match="strategy must be a Strategy instance"):
        TrendFilterStrategy("not_a_strategy")


def test_invalid_timeframe_raises_error():
    """Raises ValueError if htf_timeframe is invalid."""
    strategy = MockStrategy(Signal(SignalType.HOLD))
    with pytest.raises(ValueError, match="htf_timeframe must be a non-empty string"):
        TrendFilterStrategy(strategy, htf_timeframe="")


def test_invalid_ema_period_raises_error():
    """Raises ValueError if htf_ema_period is invalid."""
    strategy = MockStrategy(Signal(SignalType.HOLD))
    with pytest.raises(ValueError, match="htf_ema_period must be a positive integer"):
        TrendFilterStrategy(strategy, htf_ema_period=0)
    with pytest.raises(ValueError, match="htf_ema_period must be a positive integer"):
        TrendFilterStrategy(strategy, htf_ema_period=-5)


def test_missing_ohlcv_columns():
    """Returns HOLD when required OHLCV columns are missing."""
    candles = pd.DataFrame({"timestamp": pd.date_range("2024-01-01", periods=50, freq="h")})
    wrapped_strategy = MockStrategy(Signal(SignalType.BUY, confidence=0.8))
    trend_filter = TrendFilterStrategy(wrapped_strategy)
    signal = trend_filter.generate_signal(candles)
    assert signal.action == SignalType.HOLD
    assert signal.reason == "missing_ohlcv_columns"


def test_custom_htf_timeframe():
    """Uses custom htf_timeframe and htf_ema_period correctly."""
    closes = list(range(40, 110))  # 70 candles -> 35 2h candles after resample
    candles = make_htf_candles(closes)
    wrapped_strategy = MockStrategy(Signal(SignalType.BUY, confidence=0.9))
    trend_filter = TrendFilterStrategy(wrapped_strategy, htf_timeframe="2h", htf_ema_period=20)
    signal = trend_filter.generate_signal(candles)
    assert signal.action == SignalType.BUY
    assert signal.confidence == 0.9


def test_edge_case_close_equals_ema():
    """When HTF close equals HTF EMA, trend gates are not applied."""
    closes = [50.0] * 260  # 260 constant candles -> 65 4h candles
    candles = make_htf_candles(closes)
    wrapped_strategy = MockStrategy(Signal(SignalType.BUY, confidence=0.8))
    trend_filter = TrendFilterStrategy(wrapped_strategy, htf_ema_period=50)
    signal = trend_filter.generate_signal(candles)
    assert signal.action == SignalType.HOLD
    assert signal.reason == "trend_disagree_buy"
