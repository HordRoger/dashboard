"""Tests for the D011 live-readiness startup guard in TradingEngine."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

from bot.core.engine import TradingEngine
from bot.core.portfolio import Portfolio


def _make_config(mode: str, live_readiness_strict: bool = False) -> Any:
    """Return a minimal AppSettings-like mock for TradingEngine tests."""
    config = MagicMock()
    config.mode = mode
    config.live_trading.live_readiness_strict = live_readiness_strict
    return config


def _make_engine(mode: str, live_readiness_strict: bool = False) -> TradingEngine:
    return TradingEngine(
        exchange=MagicMock(),
        strategy=MagicMock(),
        portfolio=Portfolio(balance_usdt=1000.0),
        config=_make_config(mode, live_readiness_strict),
        order_fraction=0.10,
    )


def _patch_project_root(tmp_path: Path) -> Any:
    """
    Return a context manager that makes Path(__file__).parent.parent.parent
    resolve to *tmp_path* inside _check_live_readiness.

    Strategy: patch bot.core.engine.Path so that calling Path(some_file_path)
    returns a sentinel whose .parent chain ends at tmp_path.
    All other Path calls (e.g. tmp_path / "foo") fall through to the real Path.
    """
    real_path = Path

    def fake_path_factory(*args: Any, **kwargs: Any) -> Path:
        # When called with a single string that looks like the engine module file,
        # return a mock whose .parent.parent.parent is tmp_path.
        if len(args) == 1 and isinstance(args[0], str) and "engine" in args[0]:
            sentinel = MagicMock()
            sentinel.parent.parent.parent = tmp_path
            return sentinel  # type: ignore[return-value]
        return real_path(*args, **kwargs)

    return patch("bot.core.engine.Path", side_effect=fake_path_factory)


@pytest.mark.asyncio
async def test_live_mode_no_readiness_file_emits_warnings(
    caplog: pytest.LogCaptureFixture, tmp_path: Path
) -> None:
    """mode=live with no readiness file emits D011 warnings for unmet gates 1, 2, 4.

    When readiness file is missing:
    - Gate 1 (Sharpe) always fails (sharpe_ok not set)
    - Gate 2 (drawdown) always fails (drawdown_ok not set)
    - Gate 3 (paper days) passes (file missing = gate not yet triggered)
    - Gate 4 (CI/CD) fails (files don't exist in tmp_path)
    - Gate 5 (approval) passes (file missing = gate not yet triggered)
    """
    engine = _make_engine("live", live_readiness_strict=False)

    # Ensure no live_readiness.json exists in tmp_path
    readiness = tmp_path / "live_readiness.json"
    if readiness.exists():
        readiness.unlink()

    with _patch_project_root(tmp_path), caplog.at_level(logging.WARNING, logger="bot.core.engine"):
        engine._check_live_readiness()

    d011_msgs = [
        r.getMessage()
        for r in caplog.records
        if r.levelno == logging.WARNING and "D011" in r.getMessage()
    ]

    assert len(d011_msgs) >= 2, f"Expected multiple D011 warnings, got: {d011_msgs}"
    combined = " ".join(d011_msgs)
    # When file is missing: Gate 1 and Gate 2 must fire, Gate 4 must fire (CI/CD files missing)
    # Gate 3 and Gate 5 should NOT fire because file missing means "gate not yet triggered"
    assert "Gate 1" in combined, combined
    assert "Gate 2" in combined, combined
    assert "Gate 4" in combined, combined


@pytest.mark.asyncio
async def test_paper_mode_no_warnings(caplog: pytest.LogCaptureFixture) -> None:
    """mode=paper must never emit any D011 warnings regardless of readiness file state."""
    engine = _make_engine("paper", live_readiness_strict=False)

    with caplog.at_level(logging.WARNING, logger="bot.core.engine"):
        engine._check_live_readiness()

    d011_msgs = [
        r.getMessage()
        for r in caplog.records
        if r.levelno == logging.WARNING and "D011" in r.getMessage()
    ]
    assert d011_msgs == [], f"Unexpected D011 warnings in paper mode: {d011_msgs}"


@pytest.mark.asyncio
async def test_live_mode_strict_raises(tmp_path: Path) -> None:
    """mode=live with live_readiness_strict=True raises RuntimeError when gates are unmet.

    When readiness file is missing, gates 1, 2, and 4 will be unmet (regardless of
    the semantic that gate 3 and 5 are "not yet triggered"). Since there are unmet gates,
    strict mode must raise.
    """
    engine = _make_engine("live", live_readiness_strict=True)

    # No readiness file → gates 1,2,4 unmet → strict mode must raise
    readiness = tmp_path / "live_readiness.json"
    if readiness.exists():
        readiness.unlink()

    with _patch_project_root(tmp_path):
        with pytest.raises(RuntimeError, match="D011"):
            engine._check_live_readiness()
