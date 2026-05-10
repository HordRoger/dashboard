import pytest

from bot.persistence.trade_logger import TradeLogger


@pytest.mark.asyncio
async def test_init_creates_table():
    logger = TradeLogger(db_path=":memory:")
    try:
        await logger.init()

        assert logger._connection is not None
        cursor = await logger._connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'trades'"
        )
        try:
            row = await cursor.fetchone()
        finally:
            await cursor.close()

        assert row["name"] == "trades"
    finally:
        await logger.close()


@pytest.mark.asyncio
async def test_log_order_persists():
    logger = TradeLogger(db_path=":memory:")
    order = {
        "timestamp": "2026-05-08T10:00:00+00:00",
        "symbol": "BTC/USDT",
        "side": "buy",
        "amount": 0.02,
        "filled": 0.02,
        "price": 50000.0,
        "cost": 1000.0,
    }
    portfolio_snapshot = {
        "balance_usdt": 9000.0,
        "last_value": 10000.0,
        "pnl": 0.0,
    }
    try:
        await logger.init()
        await logger.log_order(order, "BUY", portfolio_snapshot)

        trades = await logger.get_all_trades()

        assert len(trades) == 1
        assert trades[0]["ts"] == "2026-05-08T10:00:00+00:00"
        assert trades[0]["symbol"] == "BTC/USDT"
        assert trades[0]["side"] == "buy"
        assert trades[0]["amount"] == pytest.approx(0.02)
        assert trades[0]["price"] == pytest.approx(50000.0)
        assert trades[0]["cost"] == pytest.approx(1000.0)
        assert trades[0]["signal"] == "BUY"
        assert trades[0]["balance_usdt"] == pytest.approx(9000.0)
        assert trades[0]["total_value"] == pytest.approx(10000.0)
        assert trades[0]["pnl"] == pytest.approx(0.0)
    finally:
        await logger.close()


@pytest.mark.asyncio
async def test_multiple_orders():
    logger = TradeLogger(db_path=":memory:")
    portfolio_snapshot = {
        "balance_usdt": 9000.0,
        "last_value": 10000.0,
        "pnl": 0.0,
    }
    try:
        await logger.init()
        for index in range(3):
            await logger.log_order(
                {
                    "timestamp": f"2026-05-08T10:0{index}:00+00:00",
                    "symbol": "BTC/USDT",
                    "side": "buy",
                    "amount": 0.01,
                    "price": 50000.0,
                    "cost": 500.0,
                },
                "BUY",
                portfolio_snapshot,
            )

        trades = await logger.get_all_trades()

        assert len(trades) == 3
        assert [trade["id"] for trade in trades] == [1, 2, 3]
    finally:
        await logger.close()


@pytest.mark.asyncio
async def test_log_order_pnl_nonzero_after_sell(tmp_path):
    """PnL passed explicitly to log_order is persisted correctly."""
    db_path = str(tmp_path / "trades_pnl.db")
    logger = TradeLogger(db_path=db_path)
    try:
        await logger.init()

        buy_order = {
            "id": "buy-1",
            "symbol": "BTC/USDT",
            "side": "buy",
            "type": "market",
            "price": 50000.0,
            "amount": 0.02,
            "cost": 1000.0,
            "status": "closed",
            "filled": 0.02,
        }
        sell_order = {
            "id": "sell-1",
            "symbol": "BTC/USDT",
            "side": "sell",
            "type": "market",
            "price": 55000.0,
            "amount": 0.02,
            "cost": 1100.0,
            "status": "closed",
            "filled": 0.02,
        }
        snapshot = {"balance_usdt": 11000.0, "positions": {}, "last_value": 11000.0}

        await logger.log_order(buy_order, "BUY", snapshot, pnl=0.0)
        await logger.log_order(sell_order, "SELL", snapshot, pnl=100.0)

        trades = await logger.get_all_trades()
        assert len(trades) == 2
        assert trades[1]["pnl"] == pytest.approx(100.0)
        assert trades[1]["pnl"] != 0.0
    finally:
        await logger.close()
