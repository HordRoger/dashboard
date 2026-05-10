import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest

from bot.core.engine import TradingEngine
from bot.core.portfolio import Portfolio


def build_minimal_engine() -> TradingEngine:
    return TradingEngine(
        exchange=MagicMock(),
        strategy=MagicMock(),
        portfolio=Portfolio(balance_usdt=1000.0),
        config=MagicMock(),
        order_fraction=0.10,
    )


@pytest.mark.asyncio
async def test_request_stop_exits_loop() -> None:
    engine = build_minimal_engine()
    first_run_complete = asyncio.Event()

    async def run_once(*_: object) -> dict[str, object]:
        first_run_complete.set()
        return {"ok": True}

    engine.run_once = AsyncMock(side_effect=run_once)  # type: ignore[method-assign]

    task = asyncio.create_task(engine.run_loop("BTC/USDT", "1m", interval_seconds=60))
    await asyncio.wait_for(first_run_complete.wait(), timeout=1)
    engine.request_stop()

    await asyncio.wait_for(task, timeout=2)
    assert task.exception() is None


@pytest.mark.asyncio
async def test_loop_runs_multiple_iterations_without_stop() -> None:
    engine = build_minimal_engine()
    target_iterations = 3

    async def run_once(*_: object) -> dict[str, object]:
        if engine.run_once.await_count >= target_iterations:
            engine.request_stop()
        return {"ok": True}

    engine.run_once = AsyncMock(side_effect=run_once)  # type: ignore[method-assign]

    task = asyncio.create_task(engine.run_loop("BTC/USDT", "1m", interval_seconds=0.05))

    await asyncio.wait_for(task, timeout=2)
    assert engine.run_once.await_count == target_iterations
    assert task.exception() is None


@pytest.mark.asyncio
async def test_request_stop_is_idempotent() -> None:
    engine = build_minimal_engine()

    engine.request_stop()
    engine.request_stop()

    assert engine._stop_event.is_set()
