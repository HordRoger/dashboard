"""Tests for RegimeRouterStrategy."""

import unittest.mock as mock

import pandas as pd
import pytest

from bot.indicators.technical import adx
from bot.strategies.base import Signal, SignalType
from bot.strategies.ma_crossover import MACrossoverStrategy
from bot.strategies.mean_reversion import MeanReversionStrategy
from bot.strategies.regime_router import RegimeRouterStrategy


def make_synthetic_ohlcv(closes, n_rows=50):
    """Create synthetic OHLCV DataFrame with guaranteed ADX warm-up."""
    if n_rows < 28:
        n_rows = 28

    all_closes = closes + [closes[-1] + i * 0.1 for i in range(n_rows - len(closes))]
    all_closes = all_closes[:n_rows]

    return pd.DataFrame(
        {
            "timestamp": range(n_rows),
            "open": all_closes,
            "high": [c + 0.5 for c in all_closes],
            "low": [c - 0.5 for c in all_closes],
            "close": all_closes,
            "volume": [1.0] * n_rows,
        }
    )


def test_router_routes_to_trend_strategy_when_adx_high():
    """Test that router delegates to trend_strategy when ADX > 25."""
    closes = [100.0 + i for i in range(50)]
    candles = pd.DataFrame(
        {
            "timestamp": range(50),
            "open": closes,
            "high": [c + 2.0 for c in closes],
            "low": [c - 0.5 for c in closes],
            "close": closes,
            "volume": [1.0] * 50,
        }
    )

    adx_vals = adx(candles, period=14)
    assert pd.notna(adx_vals.iloc[-1]) and float(adx_vals.iloc[-1]) > 25

    mock_trend = mock.MagicMock(spec=MACrossoverStrategy)
    expected_signal = Signal(SignalType.BUY, confidence=0.8, reason="test_trend")
    mock_trend.generate_signal.return_value = expected_signal

    router = RegimeRouterStrategy(
        trend_strategy=mock_trend,
        range_strategy=MeanReversionStrategy(),
        adx_period=14,
        trend_threshold=25.0,
        range_threshold=20.0,
    )

    signal = router.generate_signal(candles)

    mock_trend.generate_signal.assert_called_once()
    assert signal == expected_signal
    assert signal.action == SignalType.BUY
    assert signal.confidence == 0.8


def test_router_routes_to_range_strategy_when_adx_low():
    """Test that router delegates to range_strategy when ADX < 20."""
    closes = [100.0, 101.0, 99.5, 100.5, 99.8, 100.2] * 5 + [100.0] * 3
    candles = pd.DataFrame(
        {
            "timestamp": range(len(closes)),
            "open": closes,
            "high": [c + 0.5 for c in closes],
            "low": [c - 0.5 for c in closes],
            "close": closes,
            "volume": [1.0] * len(closes),
        }
    )

    adx_vals = adx(candles, period=14)
    if pd.notna(adx_vals.iloc[-1]):
        assert float(adx_vals.iloc[-1]) < 20

    mock_range = mock.MagicMock(spec=MeanReversionStrategy)
    expected_signal = Signal(SignalType.SELL, confidence=0.6, reason="test_range")
    mock_range.generate_signal.return_value = expected_signal

    router = RegimeRouterStrategy(
        trend_strategy=MACrossoverStrategy(),
        range_strategy=mock_range,
        adx_period=14,
        trend_threshold=25.0,
        range_threshold=20.0,
    )

    signal = router.generate_signal(candles)

    mock_range.generate_signal.assert_called_once()
    assert signal == expected_signal
    assert signal.action == SignalType.SELL
    assert signal.confidence == 0.6


def test_router_preserves_confidence():
    """Test that router forwards the sub-strategy confidence value."""
    closes = [100.0 + i for i in range(50)]
    candles = pd.DataFrame(
        {
            "timestamp": range(50),
            "open": closes,
            "high": [c + 2.0 for c in closes],
            "low": [c - 0.5 for c in closes],
            "close": closes,
            "volume": [1.0] * 50,
        }
    )

    mock_trend = mock.MagicMock(spec=MACrossoverStrategy)
    test_confidence = 0.95
    expected_signal = Signal(SignalType.BUY, confidence=test_confidence, reason="test")
    mock_trend.generate_signal.return_value = expected_signal

    router = RegimeRouterStrategy(
        trend_strategy=mock_trend,
        range_strategy=MeanReversionStrategy(),
        adx_period=14,
        trend_threshold=25.0,
        range_threshold=20.0,
    )

    signal = router.generate_signal(candles)

    assert signal.confidence == test_confidence


def test_router_hold_insufficient_data():
    """Test that router returns HOLD when there is insufficient data for ADX."""
    candles = pd.DataFrame(
        {
            "timestamp": range(10),
            "open": [100.0] * 10,
            "high": [100.5] * 10,
            "low": [99.5] * 10,
            "close": [100.0] * 10,
            "volume": [1.0] * 10,
        }
    )

    router = RegimeRouterStrategy()
    signal = router.generate_signal(candles)

    assert signal.action == SignalType.HOLD
    assert signal.confidence == 0.0
    assert signal.reason == "adx_insufficient_data"


def test_router_hold_missing_columns():
    """Test that router returns HOLD when OHLCV columns are missing."""
    candles = pd.DataFrame(
        {
            "timestamp": range(30),
            "open": [100.0] * 30,
            "low": [99.5] * 30,
            "close": [100.0] * 30,
            "volume": [1.0] * 30,
        }
    )

    router = RegimeRouterStrategy()
    signal = router.generate_signal(candles)

    assert signal.action == SignalType.HOLD
    assert signal.confidence == 0.0
    assert signal.reason == "missing_ohlcv_columns"


def test_router_defaults():
    """Test that router initializes with default strategies."""
    router = RegimeRouterStrategy()

    assert isinstance(router.trend_strategy, MACrossoverStrategy)
    assert isinstance(router.range_strategy, MeanReversionStrategy)
    assert router.adx_period == 14
    assert router.trend_threshold == 25.0
    assert router.range_threshold == 20.0


def test_router_custom_parameters():
    """Test that router accepts custom parameters."""
    custom_trend = MACrossoverStrategy(fast_period=5, slow_period=10)
    custom_range = MeanReversionStrategy(bb_period=15)

    router = RegimeRouterStrategy(
        trend_strategy=custom_trend,
        range_strategy=custom_range,
        adx_period=10,
        trend_threshold=30.0,
        range_threshold=15.0,
    )

    assert router.trend_strategy is custom_trend
    assert router.range_strategy is custom_range
    assert router.adx_period == 10
    assert router.trend_threshold == 30.0
    assert router.range_threshold == 15.0


def test_router_invalid_thresholds():
    """Test that router validation rejects invalid thresholds."""
    with pytest.raises(ValueError, match="range_threshold must be less than trend_threshold"):
        RegimeRouterStrategy(trend_threshold=20.0, range_threshold=25.0)


def test_router_invalid_adx_period():
    """Test that router validation rejects invalid ADX period."""
    with pytest.raises(ValueError, match="adx_period must be greater than zero"):
        RegimeRouterStrategy(adx_period=0)


def test_adx_trending_series():
    """Test ADX helper function with a synthetic trending series."""
    closes = [100.0 + i for i in range(50)]
    candles = pd.DataFrame(
        {
            "timestamp": range(50),
            "open": closes,
            "high": [c + 1.5 for c in closes],
            "low": [c - 0.5 for c in closes],
            "close": closes,
            "volume": [1.0] * 50,
        }
    )

    adx_vals = adx(candles, period=14)

    assert all(pd.isna(adx_vals.iloc[i]) for i in range(27))

    assert pd.notna(adx_vals.iloc[27])
    assert float(adx_vals.iloc[-1]) > 20


def test_adx_ranging_series():
    """Test ADX helper function with a ranging series."""
    closes = [100.0, 101.0, 99.5, 100.5, 99.8, 100.2] * 8 + [100.0] * 2
    candles = pd.DataFrame(
        {
            "timestamp": range(len(closes)),
            "open": closes,
            "high": [c + 0.3 for c in closes],
            "low": [c - 0.3 for c in closes],
            "close": closes,
            "volume": [1.0] * len(closes),
        }
    )

    adx_vals = adx(candles, period=14)

    assert any(pd.isna(adx_vals.iloc[i]) for i in range(10))

    if pd.notna(adx_vals.iloc[-1]):
        assert float(adx_vals.iloc[-1]) < 50


def test_adx_missing_columns():
    """Test that ADX raises ValueError when required columns are missing."""
    candles = pd.DataFrame(
        {
            "timestamp": range(30),
            "open": [100.0] * 30,
            "close": [100.0] * 30,
            "volume": [1.0] * 30,
        }
    )

    with pytest.raises(ValueError, match="must contain high, low, close columns"):
        adx(candles, period=14)


def test_adx_invalid_period():
    """Test that ADX raises ValueError with invalid period."""
    candles = make_synthetic_ohlcv([100.0] * 50)

    with pytest.raises(ValueError, match="period must be greater than zero"):
        adx(candles, period=0)
    with pytest.raises(ValueError, match="period must be greater than zero"):
        adx(candles, period=-1)
