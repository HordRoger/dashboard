from __future__ import annotations

import asyncio
import datetime
import json
import logging
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from bot.core.data_feed import candles_to_dataframe
from bot.core.portfolio import Portfolio
from bot.core.readiness import check_operator_approval, check_paper_trading_duration
from bot.exchanges.base import Exchange
from bot.notifications.telegram_notifier import TelegramNotifier
from bot.persistence.trade_logger import TradeLogger
from bot.risk.risk_manager import RiskManager
from bot.strategies.base import SignalType, Strategy
from bot.strategies.domain import RiskParams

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
        risk_params: RiskParams | None = None,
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
        self.risk_params = risk_params or RiskParams()
        self.initial_value = portfolio.balance_usdt
        self._stop_event: asyncio.Event = asyncio.Event()
        self._session_start: str = datetime.datetime.now().isoformat(timespec="seconds")

    def request_stop(self) -> None:
        _log.info("shutdown richiesto — attendo fine ciclo corrente")
        self._stop_event.set()

    def _check_live_readiness(self) -> None:
        if self.config.mode != "live":
            return
        project_root = Path(__file__).parent.parent.parent
        readiness_file = project_root / "live_readiness.json"
        data: dict[str, object] = {}
        if readiness_file.exists():
            with readiness_file.open() as f:
                data = json.load(f)
        unmet: list[str] = []
        # Gate 1
        if not data.get("sharpe_ok", False):
            _log.warning("D011 Gate 1 not satisfied: net annualized Sharpe >= 1.0 not confirmed")
            unmet.append("Gate 1 (Sharpe)")
        # Gate 2
        if not data.get("drawdown_ok", False):
            _log.warning("D011 Gate 2 not satisfied: max drawdown <= 20%% not confirmed")
            unmet.append("Gate 2 (drawdown)")
        # Gate 3 - integrated with check_paper_trading_duration()
        if not check_paper_trading_duration(readiness_file):
            paper_start = data.get("paper_start_date")
            if paper_start:
                start_date = datetime.date.fromisoformat(str(paper_start))
                days_elapsed = (datetime.date.today() - start_date).days
                _log.warning(
                    "D011 Gate 3 not satisfied: only %d days of paper trading (need 30)",
                    days_elapsed,
                )
            else:
                _log.warning("D011 Gate 3 not satisfied: paper_start_date not recorded")
            unmet.append("Gate 3 (paper days)")
        # Gate 4
        ci_yml = project_root / ".github" / "workflows" / "ci.yml"
        deploy_md = project_root / "docs" / "deploy.md"
        if not ci_yml.exists() or not deploy_md.exists():
            _log.warning("D011 Gate 4 not satisfied: CI/CD pipeline or deploy runbook missing")
            unmet.append("Gate 4 (CI/CD)")
        # Gate 5 - integrated with check_operator_approval()
        if not check_operator_approval(readiness_file):
            _log.warning("D011 Gate 5 not satisfied: operator approval not recorded")
            unmet.append("Gate 5 (approval)")
        if unmet and self.config.live_trading.live_readiness_strict:
            raise RuntimeError(
                f"D011 live-readiness gates not satisfied: {unmet}. "
                "Set live_readiness_strict: false to warn-only."
            )

    def _compute_vol_aware_fraction(self, candle_frame: pd.DataFrame) -> float | None:
        """
        Compute a volatility-aware sizing fraction.

        When volatility_target > 0:
            1. Compute realized volatility as annualized std dev of log returns
            2. Sizing fraction = volatility_target / realized_volatility
            3. Clamp to [0.01, 0.50]
        When volatility_target is 0 or unset:
            Return None to signal fallback to order_fraction

        Default lookback: 20 candles (document assumption: assumes 1h timeframe)
        Annualization factor for 1h: sqrt(365 * 24) = sqrt(8760) ≈ 93.54

        Args:
            candle_frame: DataFrame with OHLCV data, must have 'close' column

        Returns:
            float: volatility-aware fraction clamped to [0.01, 0.50]
            None: if volatility_target is unset/zero (fallback to order_fraction)
        """
        if not self.risk_params or self.risk_params.volatility_target <= 0:
            return None

        lookback = 20  # default lookback window in candles
        if len(candle_frame) < lookback:
            # Not enough data; fallback to order_fraction
            return None

        closes = candle_frame["close"].values[-lookback:]
        log_returns = np.diff(np.log(closes))

        realized_vol = np.std(log_returns) * math.sqrt(365 * 24)

        if realized_vol <= 0:
            # Avoid division by zero; fallback to order_fraction
            return None

        fraction = self.risk_params.volatility_target / realized_vol

        # Clamp to [0.01, 0.50]
        fraction = max(0.01, min(0.50, fraction))

        return fraction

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
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        position = self.portfolio.get_position(symbol)
        # Compute effective fraction: vol-aware if volatility_target > 0, fallback to order_fraction
        effective_fraction = self._compute_vol_aware_fraction(candle_frame)
        if effective_fraction is None:
            effective_fraction = self.order_fraction

        if signal.action == SignalType.BUY and position <= 0:
            budget = self.portfolio.balance_usdt * effective_fraction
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
        self._check_live_readiness()
        while not self._stop_event.is_set():
            await self.run_once(symbol, timeframe)
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=float(interval_seconds))
            except asyncio.TimeoutError:
                pass
        _log.info("shutdown completato")
