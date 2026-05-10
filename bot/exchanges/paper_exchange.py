from __future__ import annotations

import asyncio
import contextlib
import os
from datetime import datetime, timezone
from typing import Any

from bot.exchanges.base import Exchange


class PaperExchange(Exchange):
    def __init__(
        self,
        initial_balance_usdt: float = 10000.0,
        default_symbol: str = "BTC/USDT",
        balances: dict[str, float] | None = None,
        retry_attempts: int = 3,
        retry_backoff_seconds: float = 2.0,
    ) -> None:
        base_currency, quote_currency = self.split_symbol(default_symbol)
        default_balances = {quote_currency: float(initial_balance_usdt), base_currency: 0.0}
        self.balance: dict[str, float] = dict(balances or default_balances)
        self.orders: list[dict[str, Any]] = []
        self.last_close_by_symbol: dict[str, float] = {}
        self.retry_attempts = retry_attempts
        self.retry_backoff_seconds = retry_backoff_seconds
        self._client: Any | None = None

    @staticmethod
    def split_symbol(symbol: str) -> tuple[str, str]:
        if "/" not in symbol:
            raise ValueError(f"Expected symbol in BASE/QUOTE format, got {symbol!r}")
        base, quote = symbol.split("/", 1)
        return base.upper(), quote.upper()

    async def _get_client(self) -> Any:
        if self._client is None:
            try:
                with _suppress_import_stderr():
                    import ccxt.async_support as ccxt
            except ModuleNotFoundError as exc:
                raise RuntimeError("ccxt is required for Binance OHLCV data") from exc

            self._client = ccxt.binance({"enableRateLimit": True})

        return self._client

    async def fetch_ohlcv(
        self, symbol: str, timeframe: str, limit: int = 100
    ) -> list[dict[str, Any]]:
        client = await self._get_client()
        last_error: Exception | None = None

        for attempt in range(1, self.retry_attempts + 1):
            try:
                rows = await client.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
                candles = [
                    {
                        "timestamp": row[0],
                        "open": float(row[1]),
                        "high": float(row[2]),
                        "low": float(row[3]),
                        "close": float(row[4]),
                        "volume": float(row[5]),
                    }
                    for row in rows
                ]

                if candles:
                    self.last_close_by_symbol[symbol] = candles[-1]["close"]
                    self._fill_open_limit_orders(symbol)

                return candles
            except Exception as exc:  # ccxt wraps several network exceptions.
                last_error = exc
                if attempt == self.retry_attempts:
                    break
                await asyncio.sleep(self.retry_backoff_seconds * attempt)

        raise RuntimeError(f"Unable to fetch OHLCV for {symbol} {timeframe}") from last_error

    async def create_order(
        self,
        symbol: str,
        side: str,
        amount: float,
        price: float | None = None,
        type: str = "market",
    ) -> dict[str, Any]:
        side_normalized = side.lower()
        if side_normalized not in {"buy", "sell"}:
            raise ValueError(f"Unsupported side: {side!r}")
        order_type = type.lower()

        base_currency, quote_currency = self.split_symbol(symbol)
        fill_price = price if price is not None else self.last_close_by_symbol.get(symbol)
        if fill_price is None:
            raise ValueError("price is required when no last close is available")

        amount = float(amount)
        fill_price = float(fill_price)
        if amount <= 0:
            raise ValueError("amount must be greater than zero")
        if fill_price <= 0:
            raise ValueError("price must be greater than zero")

        self.balance.setdefault(base_currency, 0.0)
        self.balance.setdefault(quote_currency, 0.0)
        cost = amount * fill_price

        filled_immediately = True
        if order_type == "limit":
            last_close = self.last_close_by_symbol.get(symbol)
            if last_close is not None:
                if side_normalized == "buy" and last_close > fill_price:
                    filled_immediately = False
                elif side_normalized == "sell" and last_close < fill_price:
                    filled_immediately = False

        if filled_immediately:
            if side_normalized == "buy":
                if self.balance[quote_currency] + 1e-12 < cost:
                    raise ValueError(f"Insufficient {quote_currency} balance")
                self.balance[quote_currency] -= cost
                self.balance[base_currency] += amount
            else:
                if self.balance[base_currency] + 1e-12 < amount:
                    raise ValueError(f"Insufficient {base_currency} balance")
                self.balance[base_currency] -= amount
                self.balance[quote_currency] += cost

        order = {
            "id": f"paper-{len(self.orders) + 1}",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "symbol": symbol,
            "side": side_normalized,
            "type": order_type,
            "amount": amount,
            "filled": amount if filled_immediately else 0.0,
            "price": fill_price,
            "cost": cost,
            "status": "closed" if filled_immediately else "open",
        }
        self.orders.append(order)
        return order

    async def get_balance(self) -> dict[str, float]:
        return dict(self.balance)

    async def cancel_order(self, order_id: str, symbol: str) -> bool:
        for order in self.orders:
            if order["id"] == order_id and order["symbol"] == symbol and order["status"] == "open":
                order["status"] = "canceled"
                return True
        return False

    def _fill_open_limit_orders(self, symbol: str) -> None:
        """Re-evaluate all open limit orders for *symbol* against the current last close.

        Called automatically by fetch_ohlcv after last_close_by_symbol is updated.
        """
        new_close = self.last_close_by_symbol[symbol]
        for order in self.orders:
            if order["symbol"] != symbol:
                continue
            if order["status"] != "open":
                continue
            if order["type"] != "limit":
                continue
            base_currency, quote_currency = self.split_symbol(symbol)
            cost = order["cost"]
            if order["side"] == "buy" and new_close <= order["price"]:
                self.balance[quote_currency] -= cost
                self.balance[base_currency] += order["amount"]
                order["status"] = "closed"
                order["filled"] = order["amount"]
            elif order["side"] == "sell" and new_close >= order["price"]:
                self.balance[base_currency] -= order["amount"]
                self.balance[quote_currency] += cost
                order["status"] = "closed"
                order["filled"] = order["amount"]

    async def close(self) -> None:
        if self._client is not None:
            await self._client.close()
            self._client = None


@contextlib.contextmanager
def _suppress_import_stderr() -> Any:
    """Silence import-time stderr emitted by ccxt vendored version helpers."""
    stderr_fd = 2
    saved_fd = os.dup(stderr_fd)
    devnull_fd = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(devnull_fd, stderr_fd)
        yield
    finally:
        os.dup2(saved_fd, stderr_fd)
        os.close(saved_fd)
        os.close(devnull_fd)
