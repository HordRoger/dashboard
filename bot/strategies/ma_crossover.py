from __future__ import annotations

import pandas as pd

from bot.indicators.technical import ema
from bot.strategies.base import Signal, SignalType, Strategy


class MACrossoverStrategy(Strategy):
    def __init__(self, fast_period: int = 9, slow_period: int = 21) -> None:
        if fast_period <= 0 or slow_period <= 0:
            raise ValueError("EMA periods must be greater than zero")
        if fast_period >= slow_period:
            raise ValueError("fast_period must be lower than slow_period")
        self.fast_period = fast_period
        self.slow_period = slow_period

    def generate_signal(self, candles: pd.DataFrame) -> Signal:
        if "close" not in candles.columns:
            raise ValueError("candles must contain a 'close' column")
        if len(candles) < self.slow_period + 1:
            return Signal(SignalType.HOLD, confidence=0.0, reason="not_enough_candles")

        close = pd.to_numeric(candles["close"], errors="coerce")
        fast_ema = ema(close, self.fast_period)
        slow_ema = ema(close, self.slow_period)
        ema_frame = pd.DataFrame({"fast": fast_ema, "slow": slow_ema}).dropna()

        if len(ema_frame) < 2:
            return Signal(SignalType.HOLD, confidence=0.0, reason="not_enough_ema_values")

        previous = ema_frame.iloc[-2]
        current = ema_frame.iloc[-1]
        previous_fast = float(previous["fast"])
        previous_slow = float(previous["slow"])
        current_fast = float(current["fast"])
        current_slow = float(current["slow"])

        confidence = self._confidence(current_fast, current_slow)

        if previous_fast <= previous_slow and current_fast > current_slow:
            return Signal(SignalType.BUY, confidence=confidence, reason="ema_bullish_crossover")
        if previous_fast >= previous_slow and current_fast < current_slow:
            return Signal(SignalType.SELL, confidence=confidence, reason="ema_bearish_crossover")

        return Signal(SignalType.HOLD, confidence=0.0, reason="no_crossover")

    @staticmethod
    def _confidence(fast_value: float, slow_value: float) -> float:
        if slow_value == 0:
            return 0.5
        spread = abs(fast_value - slow_value) / abs(slow_value)
        return min(1.0, max(0.5, 0.5 + spread * 10))
