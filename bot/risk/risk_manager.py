from __future__ import annotations


class RiskManager:
    def __init__(
        self,
        max_position_pct: float = 0.02,
        max_daily_loss_pct: float = 0.01,
        max_drawdown_pct: float = 0.05,
    ) -> None:
        if not isinstance(max_position_pct, (int, float)) or max_position_pct <= 0:
            raise ValueError("max_position_pct must be a positive number")
        if not isinstance(max_daily_loss_pct, (int, float)) or max_daily_loss_pct <= 0:
            raise ValueError("max_daily_loss_pct must be a positive number")
        if not isinstance(max_drawdown_pct, (int, float)) or max_drawdown_pct <= 0:
            raise ValueError("max_drawdown_pct must be a positive number")

        self.max_position_pct = float(max_position_pct)
        self.max_daily_loss_pct = float(max_daily_loss_pct)
        self.max_drawdown_pct = float(max_drawdown_pct)

    def check_order(
        self,
        side: str,
        amount: float,
        price: float,
        portfolio_value: float,
        daily_pnl: float,
        current_drawdown: float,
    ) -> tuple[bool, str]:
        if not isinstance(side, str) or side not in {"buy", "sell"}:
            raise ValueError(f"side must be 'buy' or 'sell', got {side!r}")
        if not isinstance(amount, (int, float)) or amount <= 0:
            raise ValueError("amount must be a positive number")
        if not isinstance(price, (int, float)) or price <= 0:
            raise ValueError("price must be a positive number")
        if not isinstance(portfolio_value, (int, float)) or portfolio_value <= 0:
            raise ValueError("portfolio_value must be a positive number")
        if not isinstance(daily_pnl, (int, float)):
            raise ValueError("daily_pnl must be a number")
        if not isinstance(current_drawdown, (int, float)) or current_drawdown < 0:
            raise ValueError("current_drawdown must be a non-negative number")

        cost = float(amount) * float(price)
        max_position_value = float(portfolio_value) * self.max_position_pct
        if cost > max_position_value:
            return False, "order cost exceeds max_position_pct"

        max_daily_loss = float(portfolio_value) * self.max_daily_loss_pct
        if float(daily_pnl) < -max_daily_loss:
            return False, "daily loss exceeds max_daily_loss_pct"

        if float(current_drawdown) > self.max_drawdown_pct:
            return False, "drawdown exceeds max_drawdown_pct"

        return True, ""

    def calculate_safe_amount(self, price: float, portfolio_value: float) -> float:
        if not isinstance(price, (int, float)) or price <= 0:
            raise ValueError("price must be a positive number")
        if not isinstance(portfolio_value, (int, float)) or portfolio_value <= 0:
            raise ValueError("portfolio_value must be a positive number")
        max_position_value = float(portfolio_value) * self.max_position_pct
        return max_position_value / float(price)
