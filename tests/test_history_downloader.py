import pytest

from bot.data.history_downloader import fetch_candles, parse_iso_to_ms, write_csv


class StubClient:
    def __init__(self, batches):
        self.batches = list(batches)
        self.calls = []

    async def fetch_ohlcv(self, symbol, timeframe, since=None, limit=None):
        self.calls.append(
            {
                "symbol": symbol,
                "timeframe": timeframe,
                "since": since,
                "limit": limit,
            }
        )
        if not self.batches:
            return []
        return self.batches.pop(0)


def make_raw_candle(timestamp, close=None):
    price = float(close if close is not None else timestamp)
    return [timestamp, price, price + 1.0, price - 1.0, price, 10.0]


def test_parse_iso_to_ms_date_only():
    assert parse_iso_to_ms("2024-01-01") == 1704067200000


def test_parse_iso_to_ms_with_time():
    assert parse_iso_to_ms("2024-01-01T12:30:00") == 1704112200000


def test_parse_iso_to_ms_invalid_raises():
    with pytest.raises(ValueError):
        parse_iso_to_ms("not-a-date")


@pytest.mark.asyncio
async def test_fetch_candles_pagination():
    client = StubClient(
        [
            [make_raw_candle(0), make_raw_candle(1000), make_raw_candle(2000)],
            [make_raw_candle(3000), make_raw_candle(4000), make_raw_candle(5000)],
            [],
        ]
    )

    candles = await fetch_candles(
        client,
        "BTC/USDT",
        "1h",
        since_ms=0,
        until_ms=6000,
        limit_per_request=3,
    )

    assert [candle["timestamp"] for candle in candles] == [0, 1000, 2000, 3000, 4000, 5000]
    assert len({candle["timestamp"] for candle in candles}) == len(candles)
    assert [call["since"] for call in client.calls] == [0, 2001, 5001]


@pytest.mark.asyncio
async def test_fetch_candles_respects_until():
    client = StubClient(
        [
            [
                make_raw_candle(0),
                make_raw_candle(1000),
                make_raw_candle(2000),
                make_raw_candle(3000),
            ],
        ]
    )

    candles = await fetch_candles(
        client,
        "BTC/USDT",
        "1h",
        since_ms=0,
        until_ms=2500,
        limit_per_request=4,
    )

    assert [candle["timestamp"] for candle in candles] == [0, 1000, 2000]


def test_write_csv_writes_header(tmp_path):
    output_path = tmp_path / "candles.csv"
    candles = [
        {"timestamp": 0, "open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 10.0},
        {"timestamp": 1000, "open": 2.0, "high": 3.0, "low": 1.5, "close": 2.5, "volume": 20.0},
    ]

    write_csv(candles, output_path)

    lines = output_path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == "timestamp,open,high,low,close,volume"
    assert lines[1] == "0,1.0,2.0,0.5,1.5,10.0"
    assert lines[2] == "1000,2.0,3.0,1.5,2.5,20.0"
