from __future__ import annotations

import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _make_candle(ts: int = 0) -> dict:
    return {"timestamp": ts, "open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 10.0}


def test_download_history_prints_row_count_and_path(monkeypatch, tmp_path, capsys):
    """async_main() prints row count and --out path."""
    out_path = str(tmp_path / "out.csv")
    monkeypatch.setattr(sys, "argv", [
        "download_history.py",
        "--since", "2024-01-01",
        "--out", out_path,
    ])

    fake_candles = [_make_candle(0), _make_candle(1000)]

    import asyncio

    import scripts.download_history as script

    async def _fake_fetch(*args, **kwargs):
        return fake_candles

    with patch.object(script, "fetch_candles", new=_fake_fetch), \
         patch.object(script, "write_csv") as mock_write, \
         patch("ccxt.async_support.binance") as mock_cls:
        mock_client = AsyncMock()
        mock_client.close = AsyncMock()
        mock_cls.return_value = mock_client
        asyncio.run(script.async_main())

    captured = capsys.readouterr()
    assert "2" in captured.out
    assert out_path in captured.out
    mock_write.assert_called_once()


def test_download_history_calls_write_csv_with_out_path(monkeypatch, tmp_path):
    """write_csv is called with the --out path argument."""
    out_path = str(tmp_path / "candles.csv")
    monkeypatch.setattr(sys, "argv", [
        "download_history.py",
        "--since", "2024-01-01",
        "--out", out_path,
    ])

    fake_candles = [_make_candle()]
    captured_args: dict = {}

    import asyncio

    import scripts.download_history as script

    async def _fake_fetch(*args, **kwargs):
        return fake_candles

    def _fake_write(candles, path):
        captured_args["candles"] = candles
        captured_args["path"] = path

    with patch.object(script, "fetch_candles", new=_fake_fetch), \
         patch.object(script, "write_csv", new=_fake_write), \
         patch("ccxt.async_support.binance") as mock_cls:
        mock_client = AsyncMock()
        mock_client.close = AsyncMock()
        mock_cls.return_value = mock_client
        asyncio.run(script.async_main())

    assert captured_args["candles"] == fake_candles
    assert captured_args["path"] == out_path
