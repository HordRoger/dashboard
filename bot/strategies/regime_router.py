"""ADX-based regime router that selects sub-strategy based on market regime."""

from __future__ import annotations

import pandas as pd

from bot.indicators.technical import adx
from bot.strategies.base import Signal, SignalType, Strategy
from bot.strategies.ma_crossover import MACrossoverStrategy
from bot.strategies.mean_reversion import MeanReversionStrategy


class RegimeRouterStrategy(Strategy):
    """Routes trading signals based on ADX market regime.

    In a trending regime (ADX > trend_threshold), delegates to trend_strategy.
    In a ranging regime (ADX < range_threshold), delegates to range_strategy.
    In the transition zone (range_threshold <= ADX <= trend_threshold), returns HOLD.
    """

    def __init__(
        self,
        trend_strategy: Strategy | None = None,
        range_strategy: Strategy | None = None,
        adx_period: int = 14,
        trend_threshold: float = 25.0,
        range_threshold: float = 20.0,
    ) -> None:
        """Initialize the regime router.

        Args:
            trend_strategy: Strategy to use in trending regime (default: MACrossoverStrategy).
            range_strategy: Strategy to use in ranging regime (default: MeanReversionStrategy).
            adx_period: ADX period (default 14).
            trend_threshold: ADX value above which to use trend_strategy (default 25.0).
            range_threshold: ADX value below which to use range_strategy (default 20.0).

        Raises:
            ValueError: If parameters are invalid.
        """
        if adx_period <= 0:
            raise ValueError("adx_period must be greater than zero")
        if not isinstance(trend_threshold, (int, float)) or trend_threshold <= 0:
            raise ValueError("trend_threshold must be a positive number")
        if not isinstance(range_threshold, (int, float)) or range_threshold <= 0:
            raise ValueError("range_threshold must be a positive number")
        if range_threshold >= trend_threshold:
            raise ValueError("range_threshold must be less than trend_threshold")

        self.trend_strategy = trend_strategy or MACrossoverStrategy()
        self.range_strategy = range_strategy or MeanReversionStrategy()
        self.adx_period = adx_period
        self.trend_threshold = trend_threshold
        self.range_threshold = range_threshold

    def generate_signal(self, candles: pd.DataFrame) -> Signal:
        """Generate a signal based on the current market regime.

        Computes ADX from the input OHLCV data and delegates to the appropriate
        sub-strategy, or returns HOLD if in the transition zone or insufficient data.

        Args:
            candles: OHLCV DataFrame.

        Returns:
            Signal from the selected sub-strategy or HOLD.
        """
        required_cols = {"high", "low", "close"}
        if not required_cols.issubset(candles.columns):
            return Signal(SignalType.HOLD, confidence=0.0, reason="missing_ohlcv_columns")

        # Compute ADX
        adx_values = adx(candles, period=self.adx_period)

        # Check if ADX has enough data
        if len(adx_values) == 0 or pd.isna(adx_values.iloc[-1]):
            return Signal(SignalType.HOLD, confidence=0.0, reason="adx_insufficient_data")

        last_adx = float(adx_values.iloc[-1])

        # Route based on ADX regime
        if last_adx > self.trend_threshold:
            # Trending regime: use trend strategy
            return self.trend_strategy.generate_signal(candles)
        elif last_adx < self.range_threshold:
            # Ranging regime: use range strategy
            return self.range_strategy.generate_signal(candles)
        else:
            # Transition zone: HOLD
            return Signal(SignalType.HOLD, confidence=0.0, reason="adx_transition_zone")
