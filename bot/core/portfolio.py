from __future__ import annotations

import json
import os
import pathlib
import tempfile
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class Portfolio:
    balance_usdt: float
    positions: dict[str, float] = field(default_factory=dict)
    last_value: float | None = None

    @staticmethod
    def split_symbol(symbol: str) -> tuple[str, str]:
        if "/" not in symbol:
            raise ValueError(f"Expected symbol in BASE/QUOTE format, got {symbol!r}")
        base, quote = symbol.split("/", 1)
        return base.upper(), quote.upper()

    def get_position(self, symbol: str) -> float:
        base_currency, _ = self.split_symbol(symbol)
        return self.positions.get(base_currency, 0.0)

    def apply_order(self, order_dict: dict[str, Any], symbol: str) -> None:
        if order_dict.get("status") not in {None, "closed", "filled"}:
            return

        base_currency, quote_currency = self.split_symbol(symbol)
        if quote_currency != "USDT":
            raise ValueError("Portfolio currently supports USDT-quoted symbols only")

        side = str(order_dict["side"]).lower()
        amount = float(order_dict.get("filled") or order_dict["amount"])
        price = float(order_dict["price"])
        cost = float(order_dict.get("cost") or amount * price)

        self.positions.setdefault(base_currency, 0.0)
        if side == "buy":
            self.balance_usdt -= cost
            self.positions[base_currency] += amount
        elif side == "sell":
            self.balance_usdt += cost
            self.positions[base_currency] = max(0.0, self.positions[base_currency] - amount)
        else:
            raise ValueError(f"Unsupported order side: {side!r}")

    def get_value(self, current_price: float) -> float:
        position_value = sum(quantity * current_price for quantity in self.positions.values())
        self.last_value = self.balance_usdt + position_value
        return self.last_value

    def get_pnl(self, initial_value: float) -> float:
        current_value = self.last_value if self.last_value is not None else self.balance_usdt
        return current_value - initial_value

    def to_dict(self) -> dict[str, Any]:
        return {
            "balance_usdt": self.balance_usdt,
            "positions": dict(self.positions),
            "last_value": self.last_value,
        }

    @staticmethod
    def _validate_data(data: dict[str, Any]) -> None:
        """Validate JSON schema before deserialization."""
        required_keys = {"balance_usdt", "positions"}
        missing = required_keys - set(data.keys())
        if missing:
            raise ValueError(f"Missing required keys in portfolio JSON: {missing}")

        if "balance_usdt" not in data:
            raise ValueError("'balance_usdt' must be a numeric key")
        if not isinstance(data["balance_usdt"], (int, float)) or data["balance_usdt"] < 0:
            raise ValueError("'balance_usdt' must be a non-negative number")

        positions = data.get("positions", {})
        if not isinstance(positions, dict):
            raise ValueError("'positions' must be a dictionary")
        for currency, quantity in positions.items():
            if not isinstance(currency, str):
                raise ValueError(
                    f"Position currency must be a string, got {type(currency).__name__}"
                )
            if not isinstance(quantity, (int, float)) or quantity < 0:
                raise ValueError(f"Position quantity for {currency} must be a non-negative number")

        if "last_value" in data:
            if not isinstance(data["last_value"], (int, float, type(None))):
                raise ValueError("'last_value' must be a number or null")

    @classmethod
    def from_json(cls, path: str | os.PathLike[str]) -> "Portfolio":
        json_text = pathlib.Path(path).read_text(encoding="utf-8")
        data = json.loads(json_text)
        cls._validate_data(data)
        return cls(
            balance_usdt=float(data["balance_usdt"]),
            positions={k: float(v) for k, v in data.get("positions", {}).items()},
            last_value=data.get("last_value"),
        )

    def save_json(
        self,
        path: str | os.PathLike[str],
        *,
        session_start: str | None = None,
    ) -> None:
        p = pathlib.Path(path)
        now = datetime.now().isoformat(timespec="seconds")
        data = {
            "balance_usdt": self.balance_usdt,
            "positions": dict(self.positions),
            "session_start": session_start or now,
            "last_updated": now,
        }
        tmp_fd, tmp_path = tempfile.mkstemp(dir=p.parent, prefix=".portfolio_tmp_")
        try:
            with os.fdopen(tmp_fd, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            os.replace(tmp_path, p)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise
