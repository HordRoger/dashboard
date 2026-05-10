from __future__ import annotations

import logging
from datetime import datetime, timezone
from os import path as os_path
from pathlib import Path
from typing import Any

import aiosqlite

logger = logging.getLogger(__name__)


class TradeLogger:
    def __init__(self, db_path: str = "trades.db") -> None:
        # Allow :memory: for SQLite in-memory database tests
        if db_path != ":memory:":
            db_path = Path(db_path).resolve()
            # Only validate directory exists (not the file - SQLite will create it)
            if not os_path.exists(db_path.parent):
                raise ValueError(f"Database parent directory does not exist: {db_path.parent}")
        self.db_path = db_path
        self._connection: aiosqlite.Connection | None = None

    async def init(self) -> None:
        connection = await self._get_connection()
        await connection.execute(
            """
            CREATE TABLE IF NOT EXISTS trades (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                ts           TEXT NOT NULL,
                symbol       TEXT NOT NULL,
                side         TEXT NOT NULL,
                amount       REAL NOT NULL,
                price        REAL NOT NULL,
                cost         REAL NOT NULL,
                signal       TEXT NOT NULL,
                balance_usdt REAL NOT NULL,
                total_value  REAL NOT NULL,
                pnl          REAL NOT NULL
            )
            """
        )
        await connection.commit()

    async def log_order(
        self,
        order: dict[str, Any],
        signal_action: str,
        portfolio_snapshot: dict[str, Any],
        *,
        pnl: float = 0.0,
    ) -> None:
        connection = await self._get_connection()
        ts = str(order.get("timestamp") or datetime.now(timezone.utc).isoformat())
        amount = float(order.get("filled") or order["amount"])
        price = float(order["price"])
        cost = float(order.get("cost") or amount * price)
        balance_usdt = float(portfolio_snapshot["balance_usdt"])
        total_value = float(
            portfolio_snapshot.get("total_value")
            or portfolio_snapshot.get("last_value")
            or balance_usdt
        )

        await connection.execute(
            """
            INSERT INTO trades (
                ts,
                symbol,
                side,
                amount,
                price,
                cost,
                signal,
                balance_usdt,
                total_value,
                pnl
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ts,
                str(order["symbol"]),
                str(order["side"]),
                amount,
                price,
                cost,
                signal_action,
                balance_usdt,
                total_value,
                pnl,
            ),
        )
        await connection.commit()

    async def get_all_trades(self) -> list[dict[str, Any]]:
        connection = await self._get_connection()
        cursor = await connection.execute("SELECT * FROM trades ORDER BY id")
        try:
            rows = await cursor.fetchall()
        finally:
            await cursor.close()
        return [dict(row) for row in rows]

    async def close(self) -> None:
        if self._connection is not None:
            await self._connection.close()
            self._connection = None

    async def _get_connection(self) -> aiosqlite.Connection:
        if self._connection is None:
            self._connection = await aiosqlite.connect(self.db_path)
            self._connection.row_factory = aiosqlite.Row
        return self._connection

    async def log_order(
        self,
        order: dict[str, Any],
        signal_action: str,
        portfolio_snapshot: dict[str, Any],
        *,
        pnl: float = 0.0,
    ) -> None:
        connection = None
        try:
            connection = await self._get_connection()
            ts = str(order.get("timestamp") or datetime.now(timezone.utc).isoformat())
            amount = float(order.get("filled") or order["amount"])
            price = float(order["price"])
            cost = float(order.get("cost") or amount * price)
            balance_usdt = float(portfolio_snapshot["balance_usdt"])
            total_value = float(
                portfolio_snapshot.get("total_value")
                or portfolio_snapshot.get("last_value")
                or balance_usdt
            )

            await connection.execute(
                """
                INSERT INTO trades (
                    ts,
                    symbol,
                    side,
                    amount,
                    price,
                    cost,
                    signal,
                    balance_usdt,
                    total_value,
                    pnl
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    ts,
                    str(order["symbol"]),
                    str(order["side"]),
                    amount,
                    price,
                    cost,
                    signal_action,
                    balance_usdt,
                    total_value,
                    pnl,
                ),
            )
            await connection.commit()
        except Exception as e:
            logger.error(f"Failed to log order: {e}")
            raise
        finally:
            if connection is not None and connection is not self._connection:
                await connection.close()
