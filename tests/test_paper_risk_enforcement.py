"""Tests verifying that RiskManager gates are enforced in paper trading mode."""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from bot.core.engine import TradingEngine
from bot.core.portfolio import Portfolio
from bot.exchanges.paper_exchange import PaperExchange
from bot.risk.risk_manager import RiskManager
from bot.strategies.base import Signal, SignalType


def _make_fake_candles(price: float, n: int = 5) -> list[dict[str, object]]:
    """Return minimal OHLCV candle dicts all at the given price."""
    return [
        {
            "timestamp": i,
            "open": price,
            "high": price,
            "low": price,
            "close": price,
            "volume": 1.0,
        }
        for i in range(n)
    ]


@pytest.mark.asyncio
async def test_paper_buy_blocked_by_risk_manager_no_fill() -> None:
    """An order that exceeds max_position_pct is blocked in paper mode — no fill occurs."""
    price = 50_000.0
    balance_usdt = 100.0
    order_fraction = 0.10

    # budget = 100 * 0.10 = 10 USDT → amount = 10 / 50000 = 0.0002 BTC
    # cost = 0.0002 * 50000 = 10 USDT
    # max_position_pct = 0.02 → max_position_value = 100 * 0.02 = 2 USDT
    # 10 > 2 → order must be BLOCKED
    risk_manager = RiskManager(
        max_position_pct=0.02,
        max_daily_loss_pct=0.10,
        max_drawdown_pct=0.20,
    )

    paper_exchange = PaperExchange(
        initial_balance_usdt=balance_usdt,
        default_symbol="BTC/USDT",
    )

    strategy = MagicMock()
    strategy.generate_signal.return_value = Signal(action=SignalType.BUY, confidence=1.0)

    portfolio = Portfolio(balance_usdt=balance_usdt)

    engine = TradingEngine(
        exchange=paper_exchange,
        strategy=strategy,
        portfolio=portfolio,
        config=MagicMock(),
        order_fraction=order_fraction,
        risk_manager=risk_manager,
    )

    candles = _make_fake_candles(price)
    with patch.object(paper_exchange, "fetch_ohlcv", new=AsyncMock(return_value=candles)):
        result = await engine.run_once("BTC/USDT", "1h")

    # Order must be None — risk manager blocked it before any fill
    assert result["order"] is None, "Expected order to be blocked by RiskManager"

    # Portfolio must be unchanged — no fill occurred
    assert portfolio.balance_usdt == pytest.approx(balance_usdt)
    assert portfolio.get_position("BTC/USDT") == pytest.approx(0.0)

    # PaperExchange must have recorded no orders
    assert len(paper_exchange.orders) == 0


@pytest.mark.asyncio
async def test_paper_buy_allowed_within_risk_limits_fills() -> None:
    """An order within risk limits is NOT blocked and results in a fill in paper mode."""
    price = 50_000.0
    balance_usdt = 100.0
    order_fraction = 0.10

    # budget = 100 * 0.10 = 10 USDT → amount = 0.0002 BTC → cost = 10 USDT
    # max_position_pct = 0.50 → max_position_value = 100 * 0.50 = 50 USDT
    # 10 < 50 → order must be ALLOWED
    risk_manager = RiskManager(
        max_position_pct=0.50,
        max_daily_loss_pct=0.10,
        max_drawdown_pct=0.20,
    )

    paper_exchange = PaperExchange(
        initial_balance_usdt=balance_usdt,
        default_symbol="BTC/USDT",
    )

    strategy = MagicMock()
    strategy.generate_signal.return_value = Signal(action=SignalType.BUY, confidence=1.0)

    portfolio = Portfolio(balance_usdt=balance_usdt)

    engine = TradingEngine(
        exchange=paper_exchange,
        strategy=strategy,
        portfolio=portfolio,
        config=MagicMock(),
        order_fraction=order_fraction,
        risk_manager=risk_manager,
    )

    candles = _make_fake_candles(price)
    with patch.object(paper_exchange, "fetch_ohlcv", new=AsyncMock(return_value=candles)):
        result = await engine.run_once("BTC/USDT", "1h")

    # Order must have been placed and filled
    assert result["order"] is not None, "Expected order to be allowed by RiskManager"
    assert result["order"]["status"] == "closed"

    # Portfolio must reflect the fill
    expected_amount = (balance_usdt * order_fraction) / price
    assert portfolio.get_position("BTC/USDT") == pytest.approx(expected_amount)

    # PaperExchange must have one closed order
    assert len(paper_exchange.orders) == 1
    assert paper_exchange.orders[0]["status"] == "closed"
