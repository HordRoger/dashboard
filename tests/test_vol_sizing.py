from unittest.mock import MagicMock

import numpy as np
import pandas as pd
import pytest

from bot.core.engine import TradingEngine
from bot.core.portfolio import Portfolio
from bot.strategies.domain import RiskParams


def create_synthetic_ohlcv(
    num_candles: int, base_close: float = 100.0, volatility: float = 0.01
) -> list[tuple[int, float, float, float, float, float]]:
    """Create synthetic OHLCV data with controlled volatility."""
    closes = [base_close]
    for _ in range(num_candles - 1):
        log_return = np.random.normal(0, volatility)
        new_close = closes[-1] * np.exp(log_return)
        closes.append(new_close)

    candles = []
    for i, close in enumerate(closes):
        open_price = close * 0.99
        high = close * 1.01
        low = close * 0.99
        timestamp = (i + 1) * 3600 * 1000
        candles.append((timestamp, open_price, high, low, close, 1000.0))

    return candles


@pytest.mark.asyncio
async def test_vol_aware_sizing_high_vol_regime() -> None:
    """Test that in high-vol regime, sizing fraction is smaller."""
    high_vol_candles = create_synthetic_ohlcv(100, base_close=100.0, volatility=0.10)
    risk_params = RiskParams(volatility_target=0.15, max_position_fraction=0.1)

    engine = TradingEngine(
        exchange=MagicMock(),
        strategy=MagicMock(),
        portfolio=Portfolio(balance_usdt=1000.0),
        config=MagicMock(),
        order_fraction=0.10,
        risk_params=risk_params,
    )

    df = pd.DataFrame(
        high_vol_candles, columns=["timestamp", "open", "high", "low", "close", "volume"]
    )

    fraction = engine._compute_vol_aware_fraction(df)

    assert fraction is not None
    assert fraction < engine.order_fraction
    assert 0.01 <= fraction <= 0.50


@pytest.mark.asyncio
async def test_vol_aware_sizing_low_vol_regime() -> None:
    """Test that in low-vol regime, sizing fraction is within bounds."""
    low_vol_candles = create_synthetic_ohlcv(100, base_close=100.0, volatility=0.02)
    risk_params = RiskParams(volatility_target=0.15, max_position_fraction=0.1)

    engine = TradingEngine(
        exchange=MagicMock(),
        strategy=MagicMock(),
        portfolio=Portfolio(balance_usdt=1000.0),
        config=MagicMock(),
        order_fraction=0.10,
        risk_params=risk_params,
    )

    df = pd.DataFrame(
        low_vol_candles, columns=["timestamp", "open", "high", "low", "close", "volume"]
    )

    fraction = engine._compute_vol_aware_fraction(df)

    assert fraction is not None
    assert 0.01 <= fraction <= 0.50


@pytest.mark.asyncio
async def test_vol_aware_sizing_with_zero_volatility_target() -> None:
    """Test that with volatility_target = 0, sizing falls back to order_fraction."""
    candles = create_synthetic_ohlcv(100, base_close=100.0, volatility=0.05)
    risk_params = RiskParams(volatility_target=0.0, max_position_fraction=0.1)

    engine = TradingEngine(
        exchange=MagicMock(),
        strategy=MagicMock(),
        portfolio=Portfolio(balance_usdt=1000.0),
        config=MagicMock(),
        order_fraction=0.10,
        risk_params=risk_params,
    )

    df = pd.DataFrame(candles, columns=["timestamp", "open", "high", "low", "close", "volume"])

    fraction = engine._compute_vol_aware_fraction(df)

    assert fraction is None


@pytest.mark.asyncio
async def test_vol_aware_sizing_insufficient_lookback() -> None:
    """Test that with insufficient candles, sizing falls back to order_fraction."""
    candles = create_synthetic_ohlcv(10, base_close=100.0, volatility=0.05)
    risk_params = RiskParams(volatility_target=0.15, max_position_fraction=0.1)

    engine = TradingEngine(
        exchange=MagicMock(),
        strategy=MagicMock(),
        portfolio=Portfolio(balance_usdt=1000.0),
        config=MagicMock(),
        order_fraction=0.10,
        risk_params=risk_params,
    )

    df = pd.DataFrame(candles, columns=["timestamp", "open", "high", "low", "close", "volume"])

    fraction = engine._compute_vol_aware_fraction(df)

    assert fraction is None


@pytest.mark.asyncio
async def test_vol_aware_sizing_clamping() -> None:
    """Test that fractions are clamped to [0.01, 0.50]."""
    very_low_vol_candles = create_synthetic_ohlcv(100, base_close=100.0, volatility=0.001)
    risk_params = RiskParams(volatility_target=0.15, max_position_fraction=0.1)

    engine = TradingEngine(
        exchange=MagicMock(),
        strategy=MagicMock(),
        portfolio=Portfolio(balance_usdt=1000.0),
        config=MagicMock(),
        order_fraction=0.10,
        risk_params=risk_params,
    )

    df = pd.DataFrame(
        very_low_vol_candles, columns=["timestamp", "open", "high", "low", "close", "volume"]
    )

    fraction = engine._compute_vol_aware_fraction(df)

    assert fraction is not None
    assert fraction == 0.50
