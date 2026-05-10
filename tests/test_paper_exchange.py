import pytest

from bot.exchanges.paper_exchange import PaperExchange


@pytest.mark.asyncio
async def test_initial_balance():
    exchange = PaperExchange(initial_balance_usdt=10000.0)

    balance = await exchange.get_balance()

    assert balance["USDT"] == 10000.0
    assert balance["BTC"] == 0.0


@pytest.mark.asyncio
async def test_buy_order():
    exchange = PaperExchange(initial_balance_usdt=10000.0)
    price = 50000.0
    amount = 1000.0 / price

    order = await exchange.create_order("BTC/USDT", "buy", amount, price=price)
    balance = await exchange.get_balance()

    assert order["status"] == "closed"
    assert balance["USDT"] == pytest.approx(9000.0)
    assert balance["BTC"] == pytest.approx(amount)


@pytest.mark.asyncio
async def test_sell_order():
    exchange = PaperExchange(initial_balance_usdt=10000.0)
    buy_price = 50000.0
    sell_price = 60000.0
    amount = 1000.0 / buy_price

    await exchange.create_order("BTC/USDT", "buy", amount, price=buy_price)
    await exchange.create_order("BTC/USDT", "sell", amount, price=sell_price)
    balance = await exchange.get_balance()

    assert balance["BTC"] == pytest.approx(0.0)
    assert balance["USDT"] == pytest.approx(10200.0)


@pytest.mark.asyncio
async def test_limit_buy_order_fills_when_market_is_at_or_below_limit():
    exchange = PaperExchange(initial_balance_usdt=10000.0)
    exchange.last_close_by_symbol["BTC/USDT"] = 48900.0

    order = await exchange.create_order("BTC/USDT", "buy", 0.01, price=49000.0, type="limit")
    balance = await exchange.get_balance()

    assert order["type"] == "limit"
    assert order["status"] == "closed"
    assert order["filled"] == pytest.approx(0.01)
    assert balance["USDT"] == pytest.approx(9510.0)
    assert balance["BTC"] == pytest.approx(0.01)


@pytest.mark.asyncio
async def test_limit_buy_order_stays_open_when_market_is_above_limit():
    exchange = PaperExchange(initial_balance_usdt=10000.0)
    exchange.last_close_by_symbol["BTC/USDT"] = 49100.0
    before = await exchange.get_balance()

    order = await exchange.create_order("BTC/USDT", "buy", 0.01, price=49000.0, type="limit")
    after = await exchange.get_balance()

    assert order["type"] == "limit"
    assert order["status"] == "open"
    assert order["filled"] == pytest.approx(0.0)
    assert after == before


@pytest.mark.asyncio
async def test_limit_sell_order_fills_when_market_is_at_or_above_limit():
    exchange = PaperExchange(balances={"USDT": 10000.0, "BTC": 0.01})
    exchange.last_close_by_symbol["BTC/USDT"] = 51100.0

    order = await exchange.create_order("BTC/USDT", "sell", 0.01, price=51000.0, type="limit")
    balance = await exchange.get_balance()

    assert order["type"] == "limit"
    assert order["status"] == "closed"
    assert order["filled"] == pytest.approx(0.01)
    assert balance["USDT"] == pytest.approx(10510.0)
    assert balance["BTC"] == pytest.approx(0.0)


@pytest.mark.asyncio
async def test_limit_sell_order_stays_open_when_market_is_below_limit():
    exchange = PaperExchange(balances={"USDT": 10000.0, "BTC": 0.01})
    exchange.last_close_by_symbol["BTC/USDT"] = 50900.0
    before = await exchange.get_balance()

    order = await exchange.create_order("BTC/USDT", "sell", 0.01, price=51000.0, type="limit")
    after = await exchange.get_balance()

    assert order["type"] == "limit"
    assert order["status"] == "open"
    assert order["filled"] == pytest.approx(0.0)
    assert after == before


@pytest.mark.asyncio
async def test_explicit_market_order_still_fills_immediately():
    exchange = PaperExchange(initial_balance_usdt=10000.0)
    exchange.last_close_by_symbol["BTC/USDT"] = 60000.0

    order = await exchange.create_order("BTC/USDT", "buy", 0.01, price=50000.0, type="market")
    balance = await exchange.get_balance()

    assert order["type"] == "market"
    assert order["status"] == "closed"
    assert order["filled"] == pytest.approx(0.01)
    assert balance["USDT"] == pytest.approx(9500.0)
    assert balance["BTC"] == pytest.approx(0.01)


@pytest.mark.asyncio
async def test_limit_buy_stays_open_on_unfavorable_tick():
    """Limit buy stays open when re-evaluation tick is still unfavorable."""
    exchange = PaperExchange(initial_balance_usdt=10000.0)
    exchange.last_close_by_symbol["BTC/USDT"] = 96000.0

    order = await exchange.create_order("BTC/USDT", "buy", 0.01, price=95000.0, type="limit")
    assert order["status"] == "open"

    # Simulate unfavorable tick (96500 > 95000 — should NOT fill)
    exchange.last_close_by_symbol["BTC/USDT"] = 96500.0
    exchange._fill_open_limit_orders("BTC/USDT")

    assert order["status"] == "open"
    assert order["filled"] == pytest.approx(0.0)
    balance = await exchange.get_balance()
    assert balance["USDT"] == pytest.approx(10000.0)
    assert balance["BTC"] == pytest.approx(0.0)


@pytest.mark.asyncio
async def test_limit_buy_fills_on_next_favorable_tick():
    """Limit buy placed unfavorable; fills when subsequent tick drops below limit price."""
    exchange = PaperExchange(initial_balance_usdt=10000.0)
    exchange.last_close_by_symbol["BTC/USDT"] = 96000.0

    order = await exchange.create_order("BTC/USDT", "buy", 0.01, price=95000.0, type="limit")
    assert order["status"] == "open"

    # Simulate favorable tick (94000 <= 95000 — should fill)
    exchange.last_close_by_symbol["BTC/USDT"] = 94000.0
    exchange._fill_open_limit_orders("BTC/USDT")

    assert order["status"] == "closed"
    assert order["filled"] == pytest.approx(0.01)
    balance = await exchange.get_balance()
    assert balance["USDT"] == pytest.approx(10000.0 - 0.01 * 95000.0)
    assert balance["BTC"] == pytest.approx(0.01)


@pytest.mark.asyncio
async def test_limit_sell_fills_on_next_favorable_tick():
    """Limit sell placed unfavorable; fills when subsequent tick rises above limit price."""
    exchange = PaperExchange(balances={"USDT": 10000.0, "BTC": 0.01})
    exchange.last_close_by_symbol["BTC/USDT"] = 50000.0

    order = await exchange.create_order("BTC/USDT", "sell", 0.01, price=51000.0, type="limit")
    assert order["status"] == "open"

    # Simulate favorable tick (52000 >= 51000 — should fill)
    exchange.last_close_by_symbol["BTC/USDT"] = 52000.0
    exchange._fill_open_limit_orders("BTC/USDT")

    assert order["status"] == "closed"
    assert order["filled"] == pytest.approx(0.01)
    balance = await exchange.get_balance()
    assert balance["BTC"] == pytest.approx(0.0)
    assert balance["USDT"] == pytest.approx(10000.0 + 0.01 * 51000.0)
