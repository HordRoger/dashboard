import pytest

from bot.risk.risk_manager import RiskManager


def test_order_allowed():
    manager = RiskManager(max_position_pct=0.02, max_daily_loss_pct=0.01, max_drawdown_pct=0.05)

    allowed, reason = manager.check_order(
        side="buy",
        amount=0.002,
        price=50000.0,
        portfolio_value=10000.0,
        daily_pnl=0.0,
        current_drawdown=0.0,
    )

    assert allowed is True
    assert reason == ""


def test_order_too_large():
    manager = RiskManager(max_position_pct=0.02)

    allowed, reason = manager.check_order(
        side="buy",
        amount=0.01,
        price=50000.0,
        portfolio_value=10000.0,
        daily_pnl=0.0,
        current_drawdown=0.0,
    )

    assert allowed is False
    assert "max_position_pct" in reason


def test_daily_loss_exceeded():
    manager = RiskManager(max_daily_loss_pct=0.01)

    allowed, reason = manager.check_order(
        side="buy",
        amount=0.001,
        price=50000.0,
        portfolio_value=10000.0,
        daily_pnl=-101.0,
        current_drawdown=0.0,
    )

    assert allowed is False
    assert "max_daily_loss_pct" in reason


def test_drawdown_exceeded():
    manager = RiskManager(max_drawdown_pct=0.05)

    allowed, reason = manager.check_order(
        side="buy",
        amount=0.001,
        price=50000.0,
        portfolio_value=10000.0,
        daily_pnl=0.0,
        current_drawdown=0.051,
    )

    assert allowed is False
    assert "max_drawdown_pct" in reason


def test_safe_amount():
    manager = RiskManager(max_position_pct=0.02)

    amount = manager.calculate_safe_amount(price=50000.0, portfolio_value=10000.0)

    assert amount == pytest.approx(0.004)
    assert amount * 50000.0 <= 10000.0 * 0.02
