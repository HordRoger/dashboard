from __future__ import annotations

import argparse
import asyncio
import logging
import os
import signal
import sys

from dotenv import load_dotenv

from bot.config.settings import load_settings
from bot.core.engine import TradingEngine
from bot.core.logging_config import setup_logging
from bot.core.portfolio import Portfolio
from bot.exchanges.base import Exchange
from bot.exchanges.paper_exchange import PaperExchange
from bot.notifications.telegram_notifier import TelegramNotifier
from bot.persistence.trade_logger import TradeLogger
from bot.risk.risk_manager import RiskManager


def timeframe_to_seconds(timeframe: str) -> int:
    units = {"m": 60, "h": 3600, "d": 86400, "w": 604800}
    suffix = timeframe[-1].lower()
    if suffix not in units:
        raise ValueError(f"Unsupported timeframe: {timeframe!r}")
    return int(timeframe[:-1]) * units[suffix]


_PORTFOLIO_STATE_FILE = "portfolio_state.json"


async def build_engine(
    config_path: str,
    reset_portfolio: bool = False,
) -> tuple[TradingEngine, str, str, TradeLogger]:
    settings = load_settings(config_path)
    from bot.data.backtest_runner import build_strategy
    strategy = build_strategy(settings.strategy.name, settings.strategy.params)

    portfolio_state_path: str | None = None
    exchange: Exchange
    if settings.mode == "paper":
        exchange = PaperExchange(
            initial_balance_usdt=settings.paper_trading.initial_balance_usdt,
            default_symbol=settings.exchange.symbol,
        )
        risk_manager = RiskManager(
            max_position_pct=settings.live_trading.max_position_pct,
            max_daily_loss_pct=settings.live_trading.max_daily_loss_pct,
            max_drawdown_pct=settings.live_trading.max_drawdown_pct,
        )
        if reset_portfolio and os.path.exists(_PORTFOLIO_STATE_FILE):
            os.remove(_PORTFOLIO_STATE_FILE)
        if os.path.exists(_PORTFOLIO_STATE_FILE):
            portfolio = Portfolio.from_json(_PORTFOLIO_STATE_FILE)
        else:
            portfolio = Portfolio(balance_usdt=settings.paper_trading.initial_balance_usdt)
        portfolio_state_path = _PORTFOLIO_STATE_FILE
    elif settings.mode == "live":
        from bot.exchanges.binance_exchange import BinanceExchange

        if not settings.exchange.api_key or not settings.exchange.api_secret:
            raise ValueError("api_key e api_secret richiesti per live mode")

        exchange = BinanceExchange(
            api_key=settings.exchange.api_key,
            api_secret=settings.exchange.api_secret,
            testnet=settings.live_trading.testnet,
        )
        risk_manager = RiskManager(
            max_position_pct=settings.live_trading.max_position_pct,
            max_daily_loss_pct=settings.live_trading.max_daily_loss_pct,
            max_drawdown_pct=settings.live_trading.max_drawdown_pct,
        )
        balances = await exchange.get_balance()
        portfolio = Portfolio(balance_usdt=balances.get("USDT", 0.0))
        base_currency, _ = Portfolio.split_symbol(settings.exchange.symbol)
        portfolio.positions[base_currency] = balances.get(base_currency, 0.0)
    else:
        raise ValueError(f"Unsupported mode: {settings.mode!r}")

    logger = TradeLogger(db_path="trades.db")
    await logger.init()
    notifier = (
        TelegramNotifier(settings.telegram.token, settings.telegram.chat_id)
        if settings.telegram.enabled
        else None
    )
    engine = TradingEngine(
        exchange=exchange,
        strategy=strategy,
        portfolio=portfolio,
        config=settings,
        order_fraction=settings.order_fraction,
        trade_logger=logger,
        risk_manager=risk_manager,
        notifier=notifier,
        portfolio_state_path=portfolio_state_path,
    )
    return engine, settings.exchange.symbol, settings.exchange.timeframe, logger


async def async_main() -> None:
    parser = argparse.ArgumentParser(description="Crypto paper trading bot")
    parser.add_argument("--config", default="config.yaml", help="Path to YAML config")
    parser.add_argument("--once", action="store_true", help="Run one trading cycle and exit")
    parser.add_argument(
        "--reset-portfolio",
        action="store_true",
        help=(
            "Wipe portfolio_state.json and start fresh from config initial_balance_usdt "
            "(paper mode only)"
        ),
    )
    args = parser.parse_args()

    # Load environment variables from .env file
    load_dotenv()

    engine, symbol, timeframe, logger = await build_engine(
        args.config, reset_portfolio=args.reset_portfolio
    )
    loop = asyncio.get_running_loop()
    if sys.platform != "win32":
        loop.add_signal_handler(signal.SIGTERM, engine.request_stop)
    else:
        signal.signal(signal.SIGTERM, lambda *_: loop.call_soon_threadsafe(engine.request_stop))
    try:
        if args.once:
            await engine.run_once(symbol, timeframe)
        else:
            await engine.run_loop(
                symbol, timeframe, interval_seconds=timeframe_to_seconds(timeframe)
            )
    finally:
        close = getattr(engine.exchange, "close", None)
        if close is not None:
            await close()
        await logger.close()


def main() -> None:
    try:
        setup_logging()
        asyncio.run(async_main())
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("Bot stopped by user.")


if __name__ == "__main__":
    main()
