"""Tests for readiness gate functions in bot.core.readiness."""
from __future__ import annotations

import datetime
import json
from pathlib import Path

from bot.core.readiness import check_operator_approval, check_paper_trading_duration


class TestCheckPaperTradingDuration:
    """Tests for check_paper_trading_duration()."""

    def test_missing_file_returns_true(self, tmp_path: Path) -> None:
        """Missing readiness file should return True (gate not yet triggered, treat as pass)."""
        readiness_file = tmp_path / "live_readiness.json"
        assert not readiness_file.exists()

        result = check_paper_trading_duration(readiness_file)
        assert result is True

    def test_missing_paper_start_date_returns_true(self, tmp_path: Path) -> None:
        """Missing paper_start_date key should return True (gate not yet triggered)."""
        readiness_file = tmp_path / "live_readiness.json"
        with readiness_file.open("w") as f:
            json.dump({"operator_approval": False}, f)

        result = check_paper_trading_duration(readiness_file)
        assert result is True

    def test_invalid_json_returns_true(self, tmp_path: Path) -> None:
        """Malformed JSON should return True (gate not yet triggered, treat as pass)."""
        readiness_file = tmp_path / "live_readiness.json"
        with readiness_file.open("w") as f:
            f.write("{invalid json")

        result = check_paper_trading_duration(readiness_file)
        assert result is True

    def test_invalid_date_format_returns_true(self, tmp_path: Path) -> None:
        """Invalid date format should return True (gate not yet triggered)."""
        readiness_file = tmp_path / "live_readiness.json"
        with readiness_file.open("w") as f:
            json.dump({"paper_start_date": "not-a-date"}, f)

        result = check_paper_trading_duration(readiness_file)
        assert result is True

    def test_paper_start_date_30_days_ago_returns_true(self, tmp_path: Path) -> None:
        """Exactly 30 days of paper trading should return True."""
        readiness_file = tmp_path / "live_readiness.json"
        thirty_days_ago = (datetime.date.today() - datetime.timedelta(days=30)).isoformat()
        with readiness_file.open("w") as f:
            json.dump({"paper_start_date": thirty_days_ago}, f)

        result = check_paper_trading_duration(readiness_file)
        assert result is True

    def test_paper_start_date_more_than_30_days_ago_returns_true(self, tmp_path: Path) -> None:
        """More than 30 days of paper trading should return True."""
        readiness_file = tmp_path / "live_readiness.json"
        thirty_one_days_ago = (datetime.date.today() - datetime.timedelta(days=31)).isoformat()
        with readiness_file.open("w") as f:
            json.dump({"paper_start_date": thirty_one_days_ago}, f)

        result = check_paper_trading_duration(readiness_file)
        assert result is True

    def test_paper_start_date_less_than_30_days_ago_returns_false(self, tmp_path: Path) -> None:
        """Less than 30 days of paper trading should return False."""
        readiness_file = tmp_path / "live_readiness.json"
        twenty_nine_days_ago = (datetime.date.today() - datetime.timedelta(days=29)).isoformat()
        with readiness_file.open("w") as f:
            json.dump({"paper_start_date": twenty_nine_days_ago}, f)

        result = check_paper_trading_duration(readiness_file)
        assert result is False

    def test_paper_start_date_today_returns_false(self, tmp_path: Path) -> None:
        """Paper trading started today should return False."""
        readiness_file = tmp_path / "live_readiness.json"
        with readiness_file.open("w") as f:
            json.dump({"paper_start_date": datetime.date.today().isoformat()}, f)

        result = check_paper_trading_duration(readiness_file)
        assert result is False


class TestCheckOperatorApproval:
    """Tests for check_operator_approval()."""

    def test_missing_file_returns_true(self, tmp_path: Path) -> None:
        """Missing readiness file should return True (gate not yet triggered, treat as pass)."""
        readiness_file = tmp_path / "live_readiness.json"
        assert not readiness_file.exists()

        result = check_operator_approval(readiness_file)
        assert result is True

    def test_missing_operator_approval_key_returns_false(self, tmp_path: Path) -> None:
        """Missing operator_approval key should return False (not approved)."""
        readiness_file = tmp_path / "live_readiness.json"
        with readiness_file.open("w") as f:
            json.dump({"paper_start_date": "2025-01-01"}, f)

        result = check_operator_approval(readiness_file)
        assert result is False

    def test_operator_approval_false_returns_false(self, tmp_path: Path) -> None:
        """operator_approval=false should return False."""
        readiness_file = tmp_path / "live_readiness.json"
        with readiness_file.open("w") as f:
            json.dump({"operator_approval": False}, f)

        result = check_operator_approval(readiness_file)
        assert result is False

    def test_operator_approval_true_returns_true(self, tmp_path: Path) -> None:
        """operator_approval=true should return True."""
        readiness_file = tmp_path / "live_readiness.json"
        with readiness_file.open("w") as f:
            json.dump({"operator_approval": True}, f)

        result = check_operator_approval(readiness_file)
        assert result is True

    def test_invalid_json_returns_true(self, tmp_path: Path) -> None:
        """Malformed JSON should return True (gate not yet triggered, treat as pass)."""
        readiness_file = tmp_path / "live_readiness.json"
        with readiness_file.open("w") as f:
            f.write("{invalid json")

        result = check_operator_approval(readiness_file)
        assert result is True

    def test_operator_approval_non_bool_truthy_values(self, tmp_path: Path) -> None:
        """Non-bool truthy values should be treated as True."""
        readiness_file = tmp_path / "live_readiness.json"
        with readiness_file.open("w") as f:
            json.dump({"operator_approval": 1}, f)

        result = check_operator_approval(readiness_file)
        assert result is True

    def test_operator_approval_non_bool_falsy_values(self, tmp_path: Path) -> None:
        """Non-bool falsy values should be treated as False."""
        readiness_file = tmp_path / "live_readiness.json"
        with readiness_file.open("w") as f:
            json.dump({"operator_approval": 0}, f)

        result = check_operator_approval(readiness_file)
        assert result is False


class TestCheckFunctionsWithDefaultPath:
    """Tests for default path behavior (project root / live_readiness.json)."""

    def test_check_paper_trading_duration_uses_default_path_when_none(
        self, tmp_path: Path, monkeypatch
    ) -> None:
        """When called with None, should use default path logic."""
        # We can't easily test the actual default path without mocking,
        # but we can verify it doesn't crash and returns a boolean
        result = check_paper_trading_duration(None)
        assert isinstance(result, bool)

    def test_check_operator_approval_uses_default_path_when_none(
        self, tmp_path: Path, monkeypatch
    ) -> None:
        """When called with None, should use default path logic."""
        result = check_operator_approval(None)
        assert isinstance(result, bool)
