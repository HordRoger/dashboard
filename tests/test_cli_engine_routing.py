from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _write_candle_csv(path: Path) -> None:
    path.write_text(
        "timestamp,open,high,low,close,volume\n"
        "0,10.0,11.0,9.0,10.0,10.0\n"
        "1,10.5,11.5,9.5,10.5,10.0\n",
        encoding="utf-8",
    )


def _make_mock_research_result() -> MagicMock:
    result = MagicMock()
    result.gross_return_pct = 5.0
    result.net_return_pct = 4.0
    result.total_fees_paid = 10.0
    result.total_slippage_cost = 5.0
    result.turnover_ratio = 0.5
    result.max_drawdown_pct = 2.0
    result.annualized_volatility_pct = 15.0
    result.net_annualized_sharpe_ratio = 1.5
    result.num_trades = 2
    result.equity_curve = [10000.0, 10100.0, 10200.0]
    return result


def _make_mock_simple_result() -> MagicMock:
    result = MagicMock()
    result.summary.return_value = "Backtest Summary\nTotal return: 5.00%"
    result.final_balance_usdt = 10500.0
    result.final_position = 0.0
    result.total_return_pct = 5.0
    result.num_trades = 2
    result.sharpe_ratio = 1.0
    result.max_drawdown_pct = 2.0
    result.equity_curve = [10000.0, 10100.0, 10200.0]
    result.trades = []
    return result


def _make_mock_settings() -> MagicMock:
    settings = MagicMock()
    settings.strategy.name = "ma_crossover"
    settings.strategy.params = {}
    settings.paper_trading.initial_balance_usdt = 10000.0
    settings.order_fraction = 0.10
    return settings


class TestBacktestEngineRouting:
    def test_backtest_research_engine_prints_cost_metrics(self, monkeypatch, tmp_path, capsys):
        csv_path = tmp_path / "candles.csv"
        _write_candle_csv(csv_path)
        monkeypatch.setattr(sys, "argv", [
            "backtest.py",
            "--csv", str(csv_path),
            "--engine", "research",
        ])

        import scripts.backtest as script

        mock_result = _make_mock_research_result()
        with patch.object(script, "load_candles_from_csv", return_value=[]), \
             patch.object(script, "ResearchBacktester") as mock_bt_cls, \
             patch.object(script, "build_strategy", return_value=MagicMock()), \
             patch.object(script, "load_settings", return_value=_make_mock_settings()):
            mock_bt_cls.return_value.run.return_value = mock_result
            script.main()

        captured = capsys.readouterr()
        assert "Gross Return:" in captured.out
        assert "Net Return:" in captured.out
        assert "Net Annualized Sharpe Ratio:" in captured.out

    def test_backtest_simple_engine_prints_summary(self, monkeypatch, tmp_path, capsys):
        csv_path = tmp_path / "candles.csv"
        _write_candle_csv(csv_path)
        monkeypatch.setattr(sys, "argv", [
            "backtest.py",
            "--csv", str(csv_path),
            "--engine", "simple",
        ])

        import scripts.backtest as script

        mock_result = _make_mock_simple_result()
        with patch.object(script, "load_candles_from_csv", return_value=[]), \
             patch("bot.data.backtest_runner.run_backtest", return_value=mock_result), \
             patch.object(script, "build_strategy", return_value=MagicMock()), \
             patch.object(script, "load_settings", return_value=_make_mock_settings()):
            script.main()

        captured = capsys.readouterr()
        assert "Backtest Summary" in captured.out

    def test_backtest_defaults_to_research_engine(self, monkeypatch, tmp_path, capsys):
        csv_path = tmp_path / "candles.csv"
        _write_candle_csv(csv_path)
        monkeypatch.setattr(sys, "argv", [
            "backtest.py",
            "--csv", str(csv_path),
        ])

        import scripts.backtest as script

        mock_result = _make_mock_research_result()
        with patch.object(script, "load_candles_from_csv", return_value=[]), \
             patch.object(script, "ResearchBacktester") as mock_bt_cls, \
             patch.object(script, "build_strategy", return_value=MagicMock()), \
             patch.object(script, "load_settings", return_value=_make_mock_settings()):
            mock_bt_cls.return_value.run.return_value = mock_result
            script.main()

        captured = capsys.readouterr()
        assert "Net Annualized Sharpe Ratio:" in captured.out


class TestOptimizeMaEngineRouting:
    def test_optimize_ma_research_engine_uses_research_backtester(self, monkeypatch):
        monkeypatch.setattr(sys, "argv", [
            "optimize_ma.py",
            "--symbol", "BTC/USDT",
            "--limit", "10",
            "--engine", "research",
        ])

        import scripts.optimize_ma as script

        mock_result = _make_mock_research_result()
        mock_candles = [
            {
                "timestamp": i,
                "open": 100.0,
                "high": 101.0,
                "low": 99.0,
                "close": 100.0,
                "volume": 1.0,
            }
            for i in range(10)
        ]

        with patch("scripts.optimize_ma.fetch_candles") as mock_fetch, \
             patch("scripts.optimize_ma.ResearchBacktester") as mock_rb_cls, \
             patch("scripts.optimize_ma.MACrossoverStrategy"):
            mock_fetch.return_value = mock_candles
            mock_rb_cls.return_value.run.return_value = mock_result

            with patch("builtins.print"):
                script.main()

            assert mock_rb_cls.called

    def test_optimize_ma_simple_engine_uses_naive_backtester(self, monkeypatch):
        monkeypatch.setattr(sys, "argv", [
            "optimize_ma.py",
            "--symbol", "BTC/USDT",
            "--limit", "10",
            "--engine", "simple",
        ])

        import scripts.optimize_ma as script

        mock_result = _make_mock_simple_result()
        mock_candles = [
            {
                "timestamp": i,
                "open": 100.0,
                "high": 101.0,
                "low": 99.0,
                "close": 100.0,
                "volume": 1.0,
            }
            for i in range(10)
        ]

        with patch("scripts.optimize_ma.fetch_candles") as mock_fetch, \
             patch("scripts.optimize_ma.Backtester") as mock_bt_cls, \
             patch("scripts.optimize_ma.MACrossoverStrategy"):
            mock_fetch.return_value = mock_candles
            mock_bt_cls.return_value.run.return_value = mock_result

            with patch("builtins.print"):
                script.main()

            assert mock_bt_cls.called

    def test_optimize_ma_defaults_to_research_engine(self, monkeypatch):
        monkeypatch.setattr(sys, "argv", [
            "optimize_ma.py",
            "--symbol", "BTC/USDT",
            "--limit", "10",
        ])

        import scripts.optimize_ma as script

        mock_result = _make_mock_research_result()
        mock_candles = [
            {
                "timestamp": i,
                "open": 100.0,
                "high": 101.0,
                "low": 99.0,
                "close": 100.0,
                "volume": 1.0,
            }
            for i in range(10)
        ]

        with patch("scripts.optimize_ma.fetch_candles") as mock_fetch, \
             patch("scripts.optimize_ma.ResearchBacktester") as mock_rb_cls, \
             patch("scripts.optimize_ma.MACrossoverStrategy"):
            mock_fetch.return_value = mock_candles
            mock_rb_cls.return_value.run.return_value = mock_result

            with patch("builtins.print"):
                script.main()

            assert mock_rb_cls.called
