from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

import ccxt.async_support as ccxt

from bot.exchanges.base import Exchange

logger = logging.getLogger(__name__)


class BinanceExchange(Exchange):
    def __init__(self, api_key: str, api_secret: str, testnet: bool = True) -> None:
        self.client: Any = ccxt.binance(
            {
                "apiKey": api_key,
                "secret": api_secret,
                "enableRateLimit": True,
            }
        )
        self.retry_attempts = 3
        self.retry_backoff_seconds = 2.0

        if testnet:
            self.client.set_sandbox_mode(True)

    async def fetch_ohlcv(self, symbol: str, timeframe: str, limit: int) -> list[dict[str, Any]]:
        last_error: Exception | None = None

        for attempt in range(1, self.retry_attempts + 1):
            try:
                rows = await self.client.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
                return [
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
            except Exception as exc:  # ccxt wraps network and exchange exceptions.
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
        kwargs: dict[str, Any] = {}
        if order_type == "limit":
            if price is None:
                raise ValueError("price is required for limit orders")
            kwargs["price"] = float(price)

        for attempt in range(1, self.retry_attempts + 1):
            try:
                order = await self.client.create_order(
                    symbol=symbol,
                    type=order_type,
                    side=side_normalized,
                    amount=float(amount),
                    **kwargs,
                )
                return self._normalize_order(order, symbol, side_normalized, float(amount), price)
            except (
                ccxt.NetworkError,
                ccxt.ExchangeNotAvailable,
                ccxt.RequestTimeout,
            ) as exc:
                if attempt == self.retry_attempts:
                    raise
                logger.warning("Order placement attempt %s failed: %s", attempt, exc)
                await asyncio.sleep(self.retry_backoff_seconds * attempt)

        raise RuntimeError("Unable to create order")

    async def get_balance(self) -> dict[str, float]:
        balance = await self.client.fetch_balance()
        free_balances = balance.get("free")
        if isinstance(free_balances, dict):
            return {
                str(currency): float(value or 0.0)
                for currency, value in free_balances.items()
                if value is not None
            }

        result: dict[str, float] = {}
        metadata_keys = {"free", "used", "total", "info"}
        for currency, value in balance.items():
            if currency in metadata_keys:
                continue
            if isinstance(value, dict):
                available = value.get("free", value.get("total", 0.0))
                result[str(currency)] = float(available or 0.0)
            elif isinstance(value, int | float):
                result[str(currency)] = float(value)
        return result

    async def cancel_order(self, order_id: str, symbol: str) -> bool:
        try:
            await self.client.cancel_order(order_id, symbol)
            return True
        except Exception:
            return False

    async def close(self) -> None:
        await self.client.close()

    @staticmethod
    def _normalize_order(
        order: dict[str, Any],
        symbol: str,
        side: str,
        amount: float,
        fallback_price: float | None,
    ) -> dict[str, Any]:
        filled = _first_float(order.get("filled"), order.get("amount"), amount)
        fill_price = _first_float(order.get("average"), order.get("price"), fallback_price)
        cost = _first_float(order.get("cost"))

        if cost == 0.0 and filled > 0 and fill_price > 0:
            cost = filled * fill_price
        if fill_price == 0.0 and filled > 0 and cost > 0:
            fill_price = cost / filled

        return {
            "id": str(order.get("id", "")),
            "timestamp": _normalize_timestamp(order),
            "symbol": str(order.get("symbol") or symbol),
            "side": str(order.get("side") or side).lower(),
            "type": str(order.get("type") or "market").lower(),
            "amount": _first_float(order.get("amount"), amount),
            "filled": filled,
            "price": fill_price,
            "cost": cost,
            "status": str(order.get("status") or "closed").lower(),
        }


def _first_float(*values: Any) -> float:
    for value in values:
        if value is None:
            continue
        try:
            return float(value)
        except (TypeError, ValueError):
            continue
    return 0.0


def _normalize_timestamp(order: dict[str, Any]) -> str:
    timestamp = order.get("timestamp")
    if timestamp is not None:
        return datetime.fromtimestamp(float(timestamp) / 1000, tz=timezone.utc).isoformat()

    order_datetime = order.get("datetime")
    if order_datetime:
        return str(order_datetime)

    return datetime.now(timezone.utc).isoformat()
