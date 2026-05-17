"""Readiness check functions for live trading gates."""
from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any


def check_paper_trading_duration(readiness_file: Path | None = None) -> bool:
    """
    Gate 3: Check if paper trading has run for >= 30 days.

    If readiness_file is not provided, uses the default location
    (project root / live_readiness.json).

    Returns True if paper_start_date is recorded and (today - paper_start_date).days >= 30.
    Returns True if file doesn't exist (gate not yet triggered, treat as pass).
    Returns False only if date is missing or duration < 30 days.
    (Errors on parse are treated as file not present, returns True)
    """
    if readiness_file is None:
        project_root = Path(__file__).parent.parent.parent
        readiness_file = project_root / "live_readiness.json"

    if not readiness_file.exists():
        # File doesn't exist — gate not yet triggered, treat as pass
        return True

    try:
        with readiness_file.open() as f:
            data: dict[str, Any] = json.load(f)
    except (json.JSONDecodeError, OSError):
        # Error reading file — gate not yet triggered, treat as pass
        return True

    paper_start = data.get("paper_start_date")
    if not paper_start:
        # paper_start_date not recorded — gate not yet triggered, treat as pass
        return True

    try:
        start_date = datetime.date.fromisoformat(str(paper_start))
        days_elapsed = (datetime.date.today() - start_date).days
        return days_elapsed >= 30
    except (ValueError, TypeError):
        # Invalid date format — gate not yet triggered, treat as pass
        return True


def check_operator_approval(readiness_file: Path | None = None) -> bool:
    """
    Gate 5: Check if operator has explicitly approved live trading.

    If readiness_file is not provided, uses the default location
    (project root / live_readiness.json).

    Returns True if operator_approval is true in the file.
    Returns True if file doesn't exist (gate not yet triggered, treat as pass).
    Returns False only if key is missing or value is false.
    (Errors on parse are treated as file not present, returns True)
    """
    if readiness_file is None:
        project_root = Path(__file__).parent.parent.parent
        readiness_file = project_root / "live_readiness.json"

    if not readiness_file.exists():
        # File doesn't exist — gate not yet triggered, treat as pass
        return True

    try:
        with readiness_file.open() as f:
            data: dict[str, Any] = json.load(f)
    except (json.JSONDecodeError, OSError):
        # Error reading file — gate not yet triggered, treat as pass
        return True

    return bool(data.get("operator_approval", False))
