import pytest

from bot.core.portfolio import Portfolio


def test_apply_order_buy():
    portfolio = Portfolio(balance_usdt=10000.0)
    order = {
        "side": "buy",
        "amount": 0.02,
        "filled": 0.02,
        "price": 50000.0,
        "cost": 1000.0,
        "status": "closed",
    }

    portfolio.apply_order(order, "BTC/USDT")

    assert portfolio.balance_usdt == pytest.approx(9000.0)
    assert portfolio.positions["BTC"] == pytest.approx(0.02)


def test_get_value():
    portfolio = Portfolio(balance_usdt=9000.0, positions={"BTC": 0.02})

    value = portfolio.get_value(current_price=60000.0)

    assert value == pytest.approx(10200.0)


def test_get_pnl():
    portfolio = Portfolio(balance_usdt=9000.0, positions={"BTC": 0.02})
    portfolio.get_value(current_price=60000.0)

    pnl = portfolio.get_pnl(initial_value=10000.0)

    assert pnl == pytest.approx(200.0)


def test_portfolio_save_load_roundtrip(tmp_path):
    portfolio = Portfolio(balance_usdt=8500.0, positions={"BTC": 0.05, "ETH": 1.2})
    state_file = tmp_path / "portfolio_state.json"

    portfolio.save_json(state_file, session_start="2026-05-09T10:00:00")
    loaded = Portfolio.from_json(state_file)

    assert loaded.balance_usdt == pytest.approx(8500.0)
    assert loaded.positions["BTC"] == pytest.approx(0.05)
    assert loaded.positions["ETH"] == pytest.approx(1.2)


def test_portfolio_json_schema(tmp_path):
    import json
    portfolio = Portfolio(balance_usdt=10000.0, positions={"BTC": 0.01})
    state_file = tmp_path / "portfolio_state.json"

    portfolio.save_json(state_file, session_start="2026-05-09T09:00:00")
    data = json.loads(state_file.read_text(encoding="utf-8"))

    assert "balance_usdt" in data
    assert "positions" in data
    assert "session_start" in data
    assert "last_updated" in data
    assert data["session_start"] == "2026-05-09T09:00:00"
    assert data["balance_usdt"] == pytest.approx(10000.0)
