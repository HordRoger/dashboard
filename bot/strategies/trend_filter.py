"""Trend-filter wrapper strategy that gates signals against higher-timeframe EMA trend."""

from __future__ import annotations

import pandas as pd

from bot.indicators.technical import ema
from bot.strategies.base import Signal, SignalType, Strategy


class TrendFilterStrategy(Strategy):
    """Wraps a Strategy to gate its signals against a higher-timeframe EMA trend.

    Resamples OHLCV data to a higher timeframe, computes EMA, and allows signals
    only when the trend aligns with the wrapped strategy's direction.
    """

    def __init__(
        self,
        strategy: Strategy,
        htf_timeframe: str = "4h",
        htf_ema_period: int = 50,
    ) -> None:
        """Initialize the trend-filter wrapper.

        Args:
            strategy: The wrapped Strategy instance to gate.
            htf_timeframe: Higher-timeframe frequency string (default "4h").
            htf_ema_period: EMA period for higher-timeframe trend (default 50).

        Raises:
            ValueError: If strategy is not a Strategy instance or if parameters are invalid.
        """
        if not isinstance(strategy, Strategy):
            raise ValueError(
                f"strategy must be a Strategy instance, got {type(strategy).__name__}"
            )
        if not isinstance(htf_timeframe, str) or not htf_timeframe:
            raise ValueError("htf_timeframe must be a non-empty string")
        if not isinstance(htf_ema_period, int) or htf_ema_period <= 0:
            raise ValueError("htf_ema_period must be a positive integer")

        self.strategy = strategy
        self.htf_timeframe = htf_timeframe
        self.htf_ema_period = htf_ema_period

    def generate_signal(self, candles: pd.DataFrame) -> Signal:
        """Generate a signal from the wrapped strategy, gated by HTF trend.

        Returns the wrapped signal unchanged if trend agrees, HOLD otherwise.
        """
        # Get the wrapped strategy's signal
        wrapped_signal = self.strategy.generate_signal(candles)

        # If the wrapped strategy already returns HOLD, pass it through
        if wrapped_signal.action == SignalType.HOLD:
            return wrapped_signal

        # Check if we have the required columns for resampling
        required_cols = {"open", "high", "low", "close", "volume"}
        if not required_cols.issubset(candles.columns):
            return Signal(
                SignalType.HOLD,
                confidence=0.0,
                reason="missing_ohlcv_columns",
            )

        # Ensure we have a datetime index for resampling
        if not isinstance(candles.index, pd.DatetimeIndex):
            if "timestamp" in candles.columns:
                df = candles.copy()
                df.index = pd.to_datetime(df["timestamp"], unit="s", errors="coerce")
            else:
                return Signal(
                    SignalType.HOLD,
                    confidence=0.0,
                    reason="no_datetime_index",
                )
        else:
            df = candles.copy()

        # Resample OHLCV to higher timeframe with proper aggregation
        try:
            resampled = df.resample(self.htf_timeframe).agg(
                {
                    "open": "first",
                    "high": "max",
                    "low": "min",
                    "close": "last",
                    "volume": "sum",
                }
            )
        except Exception:
            return Signal(
                SignalType.HOLD,
                confidence=0.0,
                reason="resample_failed",
            )

        # Drop rows with NaN close (incomplete candles)
        resampled = resampled.dropna(subset=["close"])

        # Check if we have enough data for EMA
        if len(resampled) < self.htf_ema_period:
            return Signal(
                SignalType.HOLD,
                confidence=0.0,
                reason="insufficient_htf_data",
            )

        # Compute EMA on the resampled close
        htf_close = pd.to_numeric(resampled["close"], errors="coerce")
        htf_ema_values = ema(htf_close, self.htf_ema_period)

        # Get the last available HTF close and EMA
        last_htf_close = float(htf_close.iloc[-1])
        last_htf_ema = float(htf_ema_values.iloc[-1])

        # Gate the signal based on trend direction
        if wrapped_signal.action == SignalType.BUY:
            # BUY allowed only if HTF close > HTF EMA (trend up)
            if last_htf_close > last_htf_ema:
                return wrapped_signal
            return Signal(SignalType.HOLD, confidence=0.0, reason="trend_disagree_buy")

        if wrapped_signal.action == SignalType.SELL:
            # SELL allowed only if HTF close < HTF EMA (trend down)
            if last_htf_close < last_htf_ema:
                return wrapped_signal
            return Signal(SignalType.HOLD, confidence=0.0, reason="trend_disagree_sell")

        # Fallback (should not reach here given SignalType enum)
        return Signal(SignalType.HOLD, confidence=0.0, reason="unknown_signal_type")
