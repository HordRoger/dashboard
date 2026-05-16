import logging
from unittest.mock import AsyncMock, MagicMock, patch

import ccxt.async_support as ccxt
import pytest

from bot.exchanges.binance_exchange import BinanceExchange


def make_exchange(client):
    with patch("bot.exchanges.binance_exchange.ccxt.binance", return_value=client):
        return BinanceExchange("key", "secret")


@pytest.mark.asyncio
async def test_fetch_ohlcv_success():
    client = MagicMock()
    client.fetch_ohlcv = AsyncMock(
        return_value=[
            [1710000000000, 50000, 51000, 49000, 50500, 12.5],
        ]
    )
    exchange = make_exchange(client)

    candles = await exchange.fetch_ohlcv("BTC/USDT", "1h", 1)

    assert candles == [
        {
            "timestamp": 1710000000000,
            "open": 50000.0,
            "high": 51000.0,
            "low": 49000.0,
            "close": 50500.0,
            "volume": 12.5,
        }
    ]
    client.fetch_ohlcv.assert_awaited_once_with("BTC/USDT", timeframe="1h", limit=1)


@pytest.mark.asyncio
async def test_fetch_ohlcv_retry():
    client = MagicMock()
    client.fetch_ohlcv = AsyncMock(
        side_effect=[
            RuntimeError("temporary failure"),
            [[1710000000000, 50000, 51000, 49000, 50500, 12.5]],
        ]
    )
    exchange = make_exchange(client)
    exchange.retry_backoff_seconds = 0.0

    candles = await exchange.fetch_ohlcv("BTC/USDT", "1h", 1)

    assert candles[0]["close"] == 50500.0
    assert client.fetch_ohlcv.await_count == 2


@pytest.mark.asyncio
async def test_create_order_buy():
    client = MagicMock()
    client.create_order = AsyncMock(
        return_value={
            "id": "123",
            "timestamp": 1710000000000,
            "symbol": "BTC/USDT",
            "side": "buy",
            "type": "market",
            "amount": 0.01,
            "filled": 0.01,
            "average": 50000.0,
            "cost": 500.0,
            "status": "closed",
        }
    )
    exchange = make_exchange(client)

    order = await exchange.create_order("BTC/USDT", "buy", 0.01, price=49900.0)

    client.create_order.assert_awaited_once_with(
        symbol="BTC/USDT",
        type="market",
        side="buy",
        amount=0.01,
    )
    assert order["id"] == "123"
    assert order["side"] == "buy"
    assert order["type"] == "market"
    assert order["amount"] == pytest.approx(0.01)
    assert order["filled"] == pytest.approx(0.01)
    assert order["price"] == pytest.approx(50000.0)
    assert order["cost"] == pytest.approx(500.0)
    assert order["status"] == "closed"


@pytest.mark.asyncio
async def test_create_order_sell():
    client = MagicMock()
    client.create_order = AsyncMock(
        return_value={
            "id": "124",
            "timestamp": 1710000001000,
            "symbol": "BTC/USDT",
            "side": "sell",
            "type": "market",
            "amount": 0.02,
            "filled": 0.02,
            "price": 51000.0,
            "cost": 1020.0,
            "status": "closed",
        }
    )
    exchange = make_exchange(client)

    order = await exchange.create_order("BTC/USDT", "sell", 0.02, price=50900.0)

    client.create_order.assert_awaited_once_with(
        symbol="BTC/USDT",
        type="market",
        side="sell",
        amount=0.02,
    )
    assert order["id"] == "124"
    assert order["side"] == "sell"
    assert order["amount"] == pytest.approx(0.02)
    assert order["filled"] == pytest.approx(0.02)
    assert order["price"] == pytest.approx(51000.0)
    assert order["cost"] == pytest.approx(1020.0)
    assert order["status"] == "closed"


@pytest.mark.asyncio
async def test_place_order_retries_on_transient_error(caplog):
    client = MagicMock()
    client.create_order = AsyncMock(
        side_effect=[
            ccxt.NetworkError("temporary failure"),
            {
                "id": "retry-123",
                "timestamp": 1710000004000,
                "symbol": "BTC/USDT",
                "side": "buy",
                "type": "market",
                "amount": 0.01,
                "filled": 0.01,
                "average": 50000.0,
                "cost": 500.0,
                "status": "closed",
            },
        ]
    )
    exchange = make_exchange(client)
    exchange.retry_backoff_seconds = 0.0

    with caplog.at_level(logging.WARNING):
        order = await exchange.create_order("BTC/USDT", "buy", 0.01)

    assert order["id"] == "retry-123"
    assert client.create_order.await_count == 2
    assert "Order placement attempt 1 failed: temporary failure" in caplog.text


@pytest.mark.asyncio
async def test_place_order_does_not_retry_on_permanent_error():
    client = MagicMock()
    client.create_order = AsyncMock(side_effect=ccxt.InvalidOrder("bad order"))
    exchange = make_exchange(client)

    with pytest.raises(ccxt.InvalidOrder, match="bad order"):
        await exchange.create_order("BTC/USDT", "buy", 0.01)

    client.create_order.assert_awaited_once()


@pytest.mark.asyncio
async def test_create_limit_buy_order_passes_price():
    client = MagicMock()
    client.create_order = AsyncMock(
        return_value={
            "id": "125",
            "timestamp": 1710000002000,
            "symbol": "BTC/USDT",
            "side": "buy",
            "type": "limit",
            "amount": 0.01,
            "filled": 0.0,
            "price": 49000.0,
            "cost": 0.0,
            "status": "open",
        }
    )
    exchange = make_exchange(client)

    order = await exchange.create_order("BTC/USDT", "buy", 0.01, price=49000.0, type="limit")

    client.create_order.assert_awaited_once_with(
        symbol="BTC/USDT",
        type="limit",
        side="buy",
        amount=0.01,
        price=49000.0,
    )
    assert order["id"] == "125"
    assert order["type"] == "limit"
    assert order["status"] == "open"
    assert order["price"] == pytest.approx(49000.0)


@pytest.mark.asyncio
async def test_create_limit_sell_order_passes_price():
    client = MagicMock()
    client.create_order = AsyncMock(
        return_value={
            "id": "126",
            "timestamp": 1710000003000,
            "symbol": "BTC/USDT",
            "side": "sell",
            "type": "limit",
            "amount": 0.02,
            "filled": 0.02,
            "price": 51000.0,
            "cost": 1020.0,
            "status": "closed",
        }
    )
    exchange = make_exchange(client)

    order = await exchange.create_order("BTC/USDT", "sell", 0.02, price=51000.0, type="limit")

    client.create_order.assert_awaited_once_with(
        symbol="BTC/USDT",
        type="limit",
        side="sell",
        amount=0.02,
        price=51000.0,
    )
    assert order["id"] == "126"
    assert order["type"] == "limit"
    assert order["status"] == "closed"
    assert order["price"] == pytest.approx(51000.0)
