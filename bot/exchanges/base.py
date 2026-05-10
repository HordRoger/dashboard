from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class Exchange(ABC):
    @abstractmethod
    async def fetch_ohlcv(self, symbol: str, timeframe: str, limit: int) -> list[dict[str, Any]]:
        """Return OHLCV candles with timestamp, open, high, low, close, volume keys."""

    @abstractmethod
    async def create_order(
        self,
        symbol: str,
        side: str,
        amount: float,
        price: float | None = None,
        type: str = "market",
    ) -> dict[str, Any]:
        """Create an order and return an exchange-style order dictionary."""

    @abstractmethod
    async def get_balance(self) -> dict[str, float]:
        """Return balances by currency, for example {'USDT': 10000.0, 'BTC': 0.0}."""

    @abstractmethod
    async def cancel_order(self, order_id: str, symbol: str) -> bool:
        """Cancel an order by id."""
