from __future__ import annotations

import pandas as pd

from bot.indicators.technical import bollinger_bands, rsi
from bot.strategies.base import Signal, SignalType, Strategy


class MeanReversionStrategy(Strategy):
    def __init__(
        self,
        bb_period: int = 20,
        bb_std: float = 2.0,
        rsi_period: int = 14,
        rsi_oversold: float = 30.0,
        rsi_overbought: float = 70.0,
    ) -> None:
        if bb_period <= 0:
            raise ValueError("bb_period must be greater than zero")
        if bb_std <= 0:
            raise ValueError("bb_std must be greater than zero")
        if rsi_period <= 0:
            raise ValueError("rsi_period must be greater than zero")
        if not 0 < rsi_oversold < rsi_overbought < 100:
            raise ValueError("rsi thresholds must satisfy 0 < rsi_oversold < rsi_overbought < 100")
        self.bb_period = bb_period
        self.bb_std = bb_std
        self.rsi_period = rsi_period
        self.rsi_oversold = rsi_oversold
        self.rsi_overbought = rsi_overbought

    def generate_signal(self, candles: pd.DataFrame) -> Signal:
        if "close" not in candles.columns:
            raise ValueError("candles must contain a 'close' column")
        if len(candles) < max(self.bb_period, self.rsi_period) + 1:
            return Signal(SignalType.HOLD, confidence=0.0, reason="not_enough_candles")

        close = pd.to_numeric(candles["close"], errors="coerce")
        bb = bollinger_bands(close, self.bb_period, self.bb_std)
        rsi_series = rsi(close, self.rsi_period)

        lower_band = self._band(bb, "BBL", 0)
        upper_band = self._band(bb, "BBU", 2)

        last_close = float(close.iloc[-1])
        last_bbl = float(lower_band.iloc[-1])
        last_bbu = float(upper_band.iloc[-1])
        last_rsi = float(rsi_series.iloc[-1])

        if pd.isna(last_close) or pd.isna(last_bbl) or pd.isna(last_bbu) or pd.isna(last_rsi):
            return Signal(SignalType.HOLD, confidence=0.0, reason="indicator_nan")

        if last_close < last_bbl and last_rsi < self.rsi_oversold:
            confidence = self._confidence(last_bbl - last_close, last_bbl)
            return Signal(SignalType.BUY, confidence=confidence, reason="bb_lower_band_oversold")
        if last_close > last_bbu and last_rsi > self.rsi_overbought:
            confidence = self._confidence(last_close - last_bbu, last_bbu)
            return Signal(SignalType.SELL, confidence=confidence, reason="bb_upper_band_overbought")

        return Signal(SignalType.HOLD, confidence=0.0, reason="no_signal")

    @staticmethod
    def _band(bands: pd.DataFrame, prefix: str, fallback_index: int) -> pd.Series:
        matches = [column for column in bands.columns if str(column).startswith(prefix)]
        if matches:
            return bands[matches[0]]
        return bands.iloc[:, fallback_index]

    @staticmethod
    def _confidence(distance: float, band_value: float) -> float:
        if band_value == 0:
            return 0.5
        normalized_distance = distance / band_value
        return min(1.0, max(0.5, 0.5 + normalized_distance * 10))
