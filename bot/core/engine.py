from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Any

from bot.core.data_feed import candles_to_dataframe
from bot.core.portfolio import Portfolio
from bot.exchanges.base import Exchange
from bot.notifications.telegram_notifier import TelegramNotifier
from bot.persistence.trade_logger import TradeLogger
from bot.risk.risk_manager import RiskManager
from bot.strategies.base import SignalType, Strategy

_log = logging.getLogger(__name__)


class TradingEngine:
    def __init__(
        self,
        exchange: Exchange,
        strategy: Strategy,
        portfolio: Portfolio,
        config: Any,
        order_fraction: float = 0.10,
        trade_logger: TradeLogger | None = None,
        risk_manager: RiskManager | None = None,
        notifier: TelegramNotifier | None = None,
        portfolio_state_path: str | None = None,
    ) -> None:
        self.exchange = exchange
        self.strategy = strategy
        self.portfolio = portfolio
        self.config = config
        self.order_fraction = order_fraction
        self.trade_logger = trade_logger
        self.risk_manager = risk_manager
        self.notifier = notifier
        self.portfolio_state_path = portfolio_state_path
        self.initial_value = portfolio.balance_usdt
        self._stop_event: asyncio.Event = asyncio.Event()
        self._session_start: str = datetime.now().isoformat(timespec="seconds")

    def request_stop(self) -> None:
        _log.info("shutdown richiesto — attendo fine ciclo corrente")
        self._stop_event.set()

    async def run_once(self, symbol: str, timeframe: str) -> dict[str, Any]:
        candles = await self.exchange.fetch_ohlcv(symbol, timeframe, limit=100)
        candle_frame = candles_to_dataframe(candles)
        if candle_frame.empty:
            raise RuntimeError(f"No candles returned for {symbol} {timeframe}")

        signal = self.strategy.generate_signal(candle_frame)
        price = float(candle_frame.iloc[-1]["close"])
        base_currency, _ = Portfolio.split_symbol(symbol)
        order: dict[str, Any] | None = None
        total_value = self.portfolio.get_value(price)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        position = self.portfolio.get_position(symbol)
        if signal.action == SignalType.BUY and position <= 0:
            budget = self.portfolio.balance_usdt * self.order_fraction
            if budget > 0:
                amount = budget / price
                if self._order_allowed("buy", amount, price, total_value):
                    order_type = "limit" if signal.limit_price is not None else "market"
                    order_price = signal.limit_price if signal.limit_price is not None else price
                    order = await self.exchange.create_order(
                        symbol,
                        "buy",
                        amount,
                        price=order_price,
                        type=order_type,
                    )
                    self.portfolio.apply_order(order, symbol)
                    if self.notifier:
                        await self.notifier.send(
                            f"Order: {order['side'].upper()} {order['amount']:.6f} "
                            f"{symbol} @ {order['price']:.2f}"
                        )
        elif signal.action == SignalType.SELL and position > 0:
            if self._order_allowed("sell", position, price, total_value):
                order_type = "limit" if signal.limit_price is not None else "market"
                order_price = signal.limit_price if signal.limit_price is not None else price
                order = await self.exchange.create_order(
                    symbol,
                    "sell",
                    position,
                    price=order_price,
                    type=order_type,
                )
                self.portfolio.apply_order(order, symbol)
                if self.notifier:
                    await self.notifier.send(
                        f"Order: {order['side'].upper()} {order['amount']:.6f} "
                        f"{symbol} @ {order['price']:.2f}"
                    )

        total_value = self.portfolio.get_value(price)
        pnl = self.portfolio.get_pnl(self.initial_value)
        if order is not None and self.portfolio_state_path is not None:
            self.portfolio.save_json(
                self.portfolio_state_path, session_start=self._session_start
            )
        if order is not None and self.trade_logger is not None:
            await self.trade_logger.log_order(
                order, signal.action.value, self.portfolio.to_dict(), pnl=pnl
            )

        _log.info("Symbol: %s | Timeframe: %s", symbol, timeframe)
        _log.info("Signal: %s | Price: %.2f", signal.action.value, price)
        if order is not None:
            _log.info(
                "Order: %s %.8f %s @ %.2f USDT",
                order["side"].upper(),
                order["amount"],
                base_currency,
                order["price"],
            )
        else:
            _log.info("Order: none")
        _log.info(
            "Portfolio: USDT=%.2f | %s=%.8f | Total=%.2f | PnL=%+.2f",
            self.portfolio.balance_usdt,
            base_currency,
            self.portfolio.get_position(symbol),
            total_value,
            pnl,
        )

        return {
            "timestamp": timestamp,
            "symbol": symbol,
            "timeframe": timeframe,
            "signal": signal,
            "price": price,
            "order": order,
            "portfolio": self.portfolio.to_dict(),
            "pnl": pnl,
        }

    def _order_allowed(
        self,
        side: str,
        amount: float,
        price: float,
        total_value: float,
    ) -> bool:
        if self.risk_manager is None:
            return True

        daily_pnl = self.portfolio.get_pnl(self.initial_value)
        current_drawdown = 0.0
        if self.initial_value > 0:
            current_drawdown = max(0.0, (self.initial_value - total_value) / self.initial_value)
        allowed, reason = self.risk_manager.check_order(
            side,
            amount,
            price,
            portfolio_value=total_value,
            daily_pnl=daily_pnl,
            current_drawdown=current_drawdown,
        )
        if not allowed:
            _log.warning("Risk manager: ordine bloccato - %s", reason)
        return allowed

    async def run_loop(self, symbol: str, timeframe: str, interval_seconds: int = 3600) -> None:
        while not self._stop_event.is_set():
            await self.run_once(symbol, timeframe)
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=float(interval_seconds))
            except asyncio.TimeoutError:
                pass
        _log.info("shutdown completato")
