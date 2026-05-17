from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _write_candle_csv(path: Path) -> None:
    path.write_text(
        "timestamp,open,high,low,close,volume\n0,10.0,11.0,9.0,10.0,10.0\n",
        encoding="utf-8",
    )


def _make_mock_result() -> MagicMock:
    result = MagicMock()
    result.summary.return_value = "Backtest Summary\nTotal return: 0.00%"
    result.final_balance_usdt = 10000.0
    result.final_position = 0.0
    result.total_return_pct = 0.0
    result.num_trades = 0
    result.sharpe_ratio = 0.0
    result.max_drawdown_pct = 0.0
    result.equity_curve = [10000.0]
    result.trades = []
    return result


def _make_mock_settings() -> MagicMock:
    settings = MagicMock()
    settings.strategy.name = "ma_crossover"
    settings.strategy.params = {}
    settings.paper_trading.initial_balance_usdt = 10000.0
    settings.order_fraction = 0.10
    return settings


def test_backtest_prints_summary(monkeypatch, tmp_path, capsys):
    """main() prints summary when using --engine simple."""
    csv_path = tmp_path / "candles.csv"
    _write_candle_csv(csv_path)
    monkeypatch.setattr(sys, "argv", [
        "backtest.py",
        "--csv", str(csv_path),
        "--engine", "simple",
    ])

    import scripts.backtest as script

    with patch.object(script, "load_candles_from_csv", return_value=[]), \
         patch("bot.data.backtest_runner.run_backtest", return_value=_make_mock_result()), \
         patch.object(script, "build_strategy", return_value=MagicMock()), \
         patch.object(script, "load_settings", return_value=_make_mock_settings()):
        script.main()

    captured = capsys.readouterr()
    assert "Backtest Summary" in captured.out


def test_backtest_export_json_writes_file(monkeypatch, tmp_path):
    """--export-json writes a JSON file with expected keys when using --engine simple."""
    csv_path = tmp_path / "candles.csv"
    _write_candle_csv(csv_path)
    json_path = tmp_path / "result.json"
    monkeypatch.setattr(sys, "argv", [
        "backtest.py",
        "--csv", str(csv_path),
        "--engine", "simple",
        "--export-json", str(json_path),
    ])

    import scripts.backtest as script

    with patch.object(script, "load_candles_from_csv", return_value=[]), \
         patch("bot.data.backtest_runner.run_backtest", return_value=_make_mock_result()), \
         patch.object(script, "build_strategy", return_value=MagicMock()), \
         patch.object(script, "load_settings", return_value=_make_mock_settings()):
        script.main()

    assert json_path.exists()
    data = json.loads(json_path.read_text(encoding="utf-8"))
    assert "total_return_pct" in data
    assert "num_trades" in data
    assert "sharpe_ratio" in data
