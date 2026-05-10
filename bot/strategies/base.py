from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

import pandas as pd


class SignalType(str, Enum):
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


@dataclass(frozen=True)
class Signal:
    action: SignalType
    confidence: float = 0.0
    reason: str = ""
    limit_price: float | None = None

    def __post_init__(self) -> None:
        action = (
            self.action if isinstance(self.action, SignalType)
            else SignalType(str(self.action).upper())
        )
        confidence = max(0.0, min(1.0, float(self.confidence)))
        object.__setattr__(self, "action", action)
        object.__setattr__(self, "confidence", confidence)
        limit_price = self.limit_price
        if limit_price is not None:
            object.__setattr__(self, "limit_price", float(limit_price))


class Strategy(ABC):
    @abstractmethod
    def generate_signal(self, candles: pd.DataFrame) -> Signal:
        """Generate a trading signal from OHLCV candles."""
