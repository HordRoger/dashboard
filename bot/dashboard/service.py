from __future__ import annotations

import asyncio
import sqlite3
import threading
from collections import deque
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from bot.config.settings import AppSettings, load_settings
from bot.core.research_backtester import ResearchBacktester
from bot.data.backtest_runner import build_strategy, run_backtest
from bot.exchanges.paper_exchange import PaperExchange
from bot.strategies.domain import (
    CostAssumptions,
    RiskParams,
    StrategyConfig,
    StrategyFamily,
)
from main import build_engine, timeframe_to_seconds


class DashboardService:
    """Bridge between the local web dashboard and the bot runtime."""

    def __init__(
        self,
        project_root: str | Path,
        *,
        config_path: str | Path = "config.yaml",
    ) -> None:
        self.project_root = Path(project_root).resolve()
        config_candidate = Path(config_path)
        self.config_path = (
            config_candidate
            if config_candidate.is_absolute()
            else (self.project_root / config_candidate)
        )
        self.portfolio_path = self.project_root / "portfolio_state.json"
        self.trades_path = self.project_root / "trades.db"

        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(
            target=self._run_loop,
            name="dashboard-async-loop",
            daemon=True,
        )
        self._thread.start()

        self._engine: Any | None = None
        self._symbol: str | None = None
        self._timeframe: str | None = None
        self._trade_logger: Any | None = None
        self._bot_task: asyncio.Task[None] | None = None
        self._last_snapshot: dict[str, Any] | None = None
        self._last_backtest: dict[str, Any] | None = None
        self._events: deque[dict[str, str]] = deque(maxlen=100)
        self._append_event("ok", "Dashboard pronta")

    def _run_loop(self) -> None:
        asyncio.set_event_loop(self._loop)
        self._loop.run_forever()

    def close(self) -> None:
        try:
            self.stop_bot()
        finally:
            self._loop.call_soon_threadsafe(self._loop.stop)
            self._thread.join(timeout=2)

    def _submit(self, coro: Any) -> Any:
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result()

    def _append_event(self, level: str, message: str) -> None:
        self._events.appendleft(
            {
                "ts": datetime.now().strftime("%H:%M:%S"),
                "level": level,
                "message": message,
            }
        )

    @staticmethod
    def _public_config(settings: AppSettings) -> dict[str, Any]:
        data = settings.model_dump()
        data["exchange"]["api_key"] = ""
        data["exchange"]["api_secret"] = ""
        data["telegram"]["token"] = ""
        data["telegram"]["chat_id"] = ""
        return data

    def get_config(self) -> dict[str, Any]:
        return self._public_config(load_settings(self.config_path))

    def save_config(self, payload: dict[str, Any]) -> dict[str, Any]:
        current = load_settings(self.config_path).model_dump()
        merged = _deep_merge(current, payload)
        merged.setdefault("exchange", {})
        merged.setdefault("telegram", {})
        merged["exchange"]["api_key"] = ""
        merged["exchange"]["api_secret"] = ""
        merged["telegram"]["token"] = ""
        merged["telegram"]["chat_id"] = ""

        validated = AppSettings(**merged)
        if self.config_path.exists():
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            backup_path = self.config_path.with_suffix(self.config_path.suffix + f".bak.{stamp}")
            backup_path.write_text(self.config_path.read_text(encoding="utf-8"), encoding="utf-8")

        self.config_path.write_text(
            yaml.safe_dump(validated.model_dump(), sort_keys=False),
            encoding="utf-8",
        )
        self._append_event("ok", "Configurazione salvata")
        return self._public_config(validated)

    def get_status(self) -> dict[str, Any]:
        runtime = self._submit(self._runtime_status())
        settings = load_settings(self.config_path)
        trades = self._get_recent_trades(limit=25)
        trade_summary = self._get_trade_summary()
        portfolio = runtime["portfolio"] if runtime else self._read_portfolio_file(settings)
        last_snapshot = runtime["last_snapshot"] if runtime else self._last_snapshot

        price = float(last_snapshot["price"]) if last_snapshot else None
        total_value = _portfolio_total_value(portfolio, price)
        pnl = _portfolio_pnl(portfolio, settings.paper_trading.initial_balance_usdt, total_value)
        position_qty = _position_quantity(portfolio, settings.exchange.symbol)
        position_value = (position_qty * price) if price is not None else 0.0
        risk = _risk_snapshot(
            total_value=total_value,
            pnl=pnl,
            position_value=position_value,
            initial_balance=settings.paper_trading.initial_balance_usdt,
            settings=settings,
        )

        return {
            "bot_running": bool(runtime and runtime["bot_running"]),
            "config": self._public_config(settings),
            "portfolio": {
                **portfolio,
                "total_value": total_value,
                "pnl": pnl,
            },
            "position": {
                "symbol": settings.exchange.symbol,
                "quantity": position_qty,
                "value": position_value,
            },
            "risk": risk,
            "last_snapshot": last_snapshot,
            "last_backtest": self._last_backtest,
            "recent_trades": trades,
            "trade_summary": trade_summary,
            "events": list(self._events),
        }

    async def _runtime_status(self) -> dict[str, Any] | None:
        if self._engine is None:
            return None
        return {
            "bot_running": self._bot_task is not None and not self._bot_task.done(),
            "portfolio": self._engine.portfolio.to_dict(),
            "last_snapshot": self._last_snapshot,
        }

    def start_bot(self, *, confirm_live: bool = False) -> dict[str, Any]:
        settings = load_settings(self.config_path)
        if settings.mode == "live" and not confirm_live:
            raise PermissionError("Live mode richiede conferma esplicita")
        return self._submit(self._start_bot())

    async def _start_bot(self) -> dict[str, Any]:
        if self._bot_task is not None and not self._bot_task.done():
            return {"started": False, "reason": "already_running"}

        self._engine, self._symbol, self._timeframe, self._trade_logger = await build_engine(
            str(self.config_path)
        )
        self._bot_task = asyncio.create_task(self._bot_loop())
        self._append_event("ok", f"Bot avviato in modalità {self._engine.config.mode}")
        return {"started": True}

    async def _bot_loop(self) -> None:
        assert self._engine is not None
        assert self._symbol is not None
        assert self._timeframe is not None

        interval_seconds = timeframe_to_seconds(self._timeframe)
        try:
            while not self._engine._stop_event.is_set():  # noqa: SLF001
                snapshot = await self._engine.run_once(self._symbol, self._timeframe)
                self._last_snapshot = _normalize_snapshot(snapshot)
                self._append_event(
                    "ok",
                    (
                        f"Ciclo completato · {self._last_snapshot['signal']['action']} "
                        f"@ {self._last_snapshot['price']:.2f}"
                    ),
                )
                try:
                    await asyncio.wait_for(
                        self._engine._stop_event.wait(),  # noqa: SLF001
                        timeout=float(interval_seconds),
                    )
                except asyncio.TimeoutError:
                    pass
        except Exception as exc:
            self._append_event("err", f"Errore bot: {exc}")
            raise
        finally:
            await self._close_runtime()

    def stop_bot(self) -> dict[str, Any]:
        return self._submit(self._stop_bot())

    async def _stop_bot(self) -> dict[str, Any]:
        if self._engine is None or self._bot_task is None:
            return {"stopped": False, "reason": "not_running"}

        self._engine.request_stop()
        await self._bot_task
        self._append_event("info", "Bot fermato")
        return {"stopped": True}

    async def _close_runtime(self) -> None:
        if self._engine is not None:
            close = getattr(self._engine.exchange, "close", None)
            if close is not None:
                await close()
        if self._trade_logger is not None:
            await self._trade_logger.close()
        self._engine = None
        self._symbol = None
        self._timeframe = None
        self._trade_logger = None
        self._bot_task = None

    def run_once(self, *, confirm_live: bool = False) -> dict[str, Any]:
        settings = load_settings(self.config_path)
        if settings.mode == "live" and not confirm_live:
            raise PermissionError("Live mode richiede conferma esplicita")
        return self._submit(self._run_once())

    async def _run_once(self) -> dict[str, Any]:
        if self._bot_task is not None and not self._bot_task.done():
            raise RuntimeError("Ferma il bot prima di eseguire un ciclo manuale")

        engine, symbol, timeframe, logger = await build_engine(str(self.config_path))
        try:
            snapshot = await engine.run_once(symbol, timeframe)
            normalized = _normalize_snapshot(snapshot)
            self._last_snapshot = normalized
            self._append_event(
                "ok",
                (
                    f"Ciclo manuale completato · {normalized['signal']['action']} "
                    f"@ {normalized['price']:.2f}"
                ),
            )
            return normalized
        finally:
            close = getattr(engine.exchange, "close", None)
            if close is not None:
                await close()
            await logger.close()

    def get_market_data(
        self,
        *,
        symbol: str | None = None,
        timeframe: str | None = None,
        limit: int = 100,
    ) -> dict[str, Any]:
        settings = load_settings(self.config_path)
        return self._submit(
            self._get_market_data(
                symbol=symbol or settings.exchange.symbol,
                timeframe=timeframe or settings.exchange.timeframe,
                limit=limit,
            )
        )

    async def _get_market_data(self, *, symbol: str, timeframe: str, limit: int) -> dict[str, Any]:
        exchange = PaperExchange(default_symbol=symbol)
        try:
            candles = await exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        finally:
            await exchange.close()
        return {
            "symbol": symbol,
            "timeframe": timeframe,
            "candles": candles,
        }

    def run_backtest(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._submit(self._run_backtest(payload))

    async def _run_backtest(self, payload: dict[str, Any]) -> dict[str, Any]:
        settings = load_settings(self.config_path)
        symbol = str(payload.get("symbol") or settings.exchange.symbol)
        timeframe = str(payload.get("timeframe") or settings.exchange.timeframe)
        limit = int(payload.get("limit") or 500)
        strategy_name = str(payload.get("strategy") or settings.strategy.name)
        strategy_params = dict(payload.get("params") or settings.strategy.params)
        initial_balance = float(
            payload.get("initial_balance_usdt")
            or settings.paper_trading.initial_balance_usdt
        )
        order_fraction = float(payload.get("order_fraction") or settings.order_fraction)

        candles = await self._fetch_candles(symbol=symbol, timeframe=timeframe, limit=limit)
        strategy = build_strategy(strategy_name, strategy_params)
        result = run_backtest(
            candles,
            strategy,
            initial_balance=initial_balance,
            order_fraction=order_fraction,
            timeframe=timeframe,
        )
        payload_out = {
            "kind": "standard",
            "symbol": symbol,
            "timeframe": timeframe,
            "strategy": strategy_name,
            "params": strategy_params,
            "num_candles": len(candles),
            "final_balance_usdt": result.final_balance_usdt,
            "final_position": result.final_position,
            "total_return_pct": result.total_return_pct,
            "num_trades": result.num_trades,
            "sharpe_ratio": result.sharpe_ratio,
            "max_drawdown_pct": result.max_drawdown_pct,
            "equity_curve": result.equity_curve,
            "trades": result.trades,
        }
        self._last_backtest = payload_out
        self._append_event(
            "ok",
            (
                f"Backtest completato · {strategy_name} · "
                f"Sharpe {result.sharpe_ratio:.2f} · Return {result.total_return_pct:+.2f}%"
            ),
        )
        return payload_out

    def run_research_backtest(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._submit(self._run_research_backtest(payload))

    async def _run_research_backtest(self, payload: dict[str, Any]) -> dict[str, Any]:
        settings = load_settings(self.config_path)
        symbol = str(payload.get("symbol") or settings.exchange.symbol)
        timeframe = str(payload.get("timeframe") or settings.exchange.timeframe)
        limit = int(payload.get("limit") or 500)
        strategy_name = str(payload.get("strategy") or settings.strategy.name)
        strategy_params = dict(payload.get("params") or settings.strategy.params)
        initial_balance = float(
            payload.get("initial_balance_usdt")
            or settings.paper_trading.initial_balance_usdt
        )
        max_position_fraction = float(
            payload.get("max_position_fraction") or settings.order_fraction
        )
        fee_rate_bps = float(payload.get("fee_rate_bps") or 10.0)
        slippage_bps = float(payload.get("slippage_bps") or 5.0)

        candles = await self._fetch_candles(symbol=symbol, timeframe=timeframe, limit=limit)
        strategy = build_strategy(strategy_name, strategy_params)
        config = StrategyConfig(
            family=StrategyFamily.TIME_SERIES_MOMENTUM,
            risk_params=RiskParams(max_position_fraction=max_position_fraction),
            cost_assumptions=CostAssumptions(
                fee_rate_bps=fee_rate_bps,
                slippage_bps=slippage_bps,
            ),
        )
        result = ResearchBacktester(
            strategy=strategy,
            config=config,
            initial_balance_usdt=initial_balance,
            timeframe=timeframe,
        ).run(candles)
        payload_out = {
            "kind": "research",
            "symbol": symbol,
            "timeframe": timeframe,
            "strategy": strategy_name,
            "params": strategy_params,
            "num_candles": len(candles),
            "gross_return_pct": result.gross_return_pct,
            "net_return_pct": result.net_return_pct,
            "total_fees_paid": result.total_fees_paid,
            "total_slippage_cost": result.total_slippage_cost,
            "turnover_ratio": result.turnover_ratio,
            "max_drawdown_pct": result.max_drawdown_pct,
            "num_trades": result.num_trades,
            "annualized_volatility_pct": result.annualized_volatility_pct,
            "net_annualized_sharpe_ratio": result.net_annualized_sharpe_ratio,
            "equity_curve": result.equity_curve,
        }
        self._last_backtest = payload_out
        self._append_event(
            "ok",
            (
                f"Research backtest completato · {strategy_name} · "
                f"Net {result.net_return_pct:+.2f}%"
            ),
        )
        return payload_out

    def run_grid_search(self, payload: dict[str, Any]) -> dict[str, Any]:
        return self._submit(self._run_grid_search(payload))

    async def _run_grid_search(self, payload: dict[str, Any]) -> dict[str, Any]:
        from scripts.optimize_ma import run_grid_search_research

        settings = load_settings(self.config_path)
        symbol = str(payload.get("symbol") or settings.exchange.symbol)
        timeframe = str(payload.get("timeframe") or settings.exchange.timeframe)
        limit = int(payload.get("limit") or 500)
        candles = await self._fetch_candles(symbol=symbol, timeframe=timeframe, limit=limit)
        results = run_grid_search_research(candles)
        payload_out = {
            "symbol": symbol,
            "timeframe": timeframe,
            "num_candles": len(candles),
            "results": results,
        }
        self._append_event("ok", f"Grid search completata · {len(results)} combinazioni")
        return payload_out

    async def _fetch_candles(self, *, symbol: str, timeframe: str, limit: int) -> list[dict]:
        exchange = PaperExchange(default_symbol=symbol)
        try:
            return await exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
        finally:
            await exchange.close()

    def _read_portfolio_file(self, settings: AppSettings) -> dict[str, Any]:
        if not self.portfolio_path.exists():
            return {
                "balance_usdt": settings.paper_trading.initial_balance_usdt,
                "positions": {},
                "last_value": settings.paper_trading.initial_balance_usdt,
            }

        import json

        data = json.loads(self.portfolio_path.read_text(encoding="utf-8"))
        return {
            "balance_usdt": float(data.get("balance_usdt", 0.0)),
            "positions": {
                str(symbol): float(quantity)
                for symbol, quantity in dict(data.get("positions", {})).items()
            },
            "last_value": (
                float(data["last_value"])
                if data.get("last_value") is not None
                else None
            ),
        }

    def _get_recent_trades(self, *, limit: int) -> list[dict[str, Any]]:
        if not self.trades_path.exists():
            return []
        connection = sqlite3.connect(self.trades_path)
        connection.row_factory = sqlite3.Row
        try:
            rows = connection.execute(
                """
                SELECT ts, symbol, side, amount, price, cost, signal, balance_usdt, total_value, pnl
                FROM trades
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            connection.close()

    def _get_trade_summary(self) -> dict[str, int]:
        if not self.trades_path.exists():
            return {"total_count": 0}
        connection = sqlite3.connect(self.trades_path)
        try:
            row = connection.execute(
                """
                SELECT COUNT(*) AS total_count
                FROM trades
                """
            ).fetchone()
            return {"total_count": int(row[0] or 0)}
        finally:
            connection.close()


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = dict(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(dict(merged[key]), value)
        else:
            merged[key] = value
    return merged


def _normalize_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
    signal = snapshot["signal"]
    return {
        "timestamp": snapshot["timestamp"],
        "symbol": snapshot["symbol"],
        "timeframe": snapshot["timeframe"],
        "price": float(snapshot["price"]),
        "signal": {
            "action": signal.action.value,
            "confidence": float(signal.confidence),
            "reason": signal.reason,
            "limit_price": signal.limit_price,
        },
        "order": snapshot["order"],
        "portfolio": snapshot["portfolio"],
        "pnl": float(snapshot["pnl"]),
    }


def _portfolio_total_value(portfolio: dict[str, Any], price: float | None) -> float:
    if portfolio.get("last_value") is not None:
        return float(portfolio["last_value"])
    positions = dict(portfolio.get("positions", {}))
    if price is None:
        return float(portfolio.get("balance_usdt", 0.0))
    return float(portfolio.get("balance_usdt", 0.0)) + sum(
        float(quantity) * price for quantity in positions.values()
    )


def _portfolio_pnl(
    portfolio: dict[str, Any],
    initial_balance: float,
    total_value: float,
) -> float:
    if portfolio.get("last_value") is None and not portfolio.get("positions"):
        return 0.0
    return total_value - initial_balance


def _position_quantity(portfolio: dict[str, Any], symbol: str) -> float:
    base_currency = symbol.split("/", 1)[0].upper()
    return float(dict(portfolio.get("positions", {})).get(base_currency, 0.0))


def _risk_snapshot(
    *,
    total_value: float,
    pnl: float,
    position_value: float,
    initial_balance: float,
    settings: AppSettings,
) -> dict[str, Any]:
    position_pct = (position_value / total_value) if total_value > 0 else 0.0
    daily_loss_pct = max(0.0, (-pnl / initial_balance)) if initial_balance > 0 else 0.0
    drawdown_pct = max(0.0, (initial_balance - total_value) / initial_balance)
    return {
        "position_pct": position_pct,
        "daily_loss_pct": daily_loss_pct,
        "drawdown_pct": drawdown_pct,
        "limits": {
            "max_position_pct": settings.live_trading.max_position_pct,
            "max_daily_loss_pct": settings.live_trading.max_daily_loss_pct,
            "max_drawdown_pct": settings.live_trading.max_drawdown_pct,
        },
    }
