from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bot.data.history_downloader import fetch_candles, parse_iso_to_ms, write_csv  # noqa: E402


async def async_main() -> None:
    parser = argparse.ArgumentParser(description="Download historical OHLCV candles from Binance")
    parser.add_argument("--symbol", default="BTC/USDT", help="Market symbol, e.g. BTC/USDT")
    parser.add_argument("--timeframe", default="1h", help="ccxt timeframe, e.g. 1h")
    parser.add_argument("--since", required=True, help="Start date as YYYY-MM-DD")
    parser.add_argument(
        "--limit", type=int, default=1000, help="Max candles per request (default 1000)"
    )
    parser.add_argument(
        "--out", default="history.csv", help="Output CSV path (default history.csv)"
    )
    args = parser.parse_args()

    since_ms = parse_iso_to_ms(args.since)
    until_ms = int(datetime.now(timezone.utc).timestamp() * 1000)

    import ccxt.async_support as ccxt

    client = ccxt.binance({"enableRateLimit": True})
    try:
        candles = await fetch_candles(
            client,
            args.symbol,
            args.timeframe,
            since_ms,
            until_ms,
            limit_per_request=args.limit,
        )
        write_csv(candles, args.out)
    finally:
        await client.close()

    print(f"Rows written: {len(candles)}")
    print(f"Output: {args.out}")


def main() -> None:
    asyncio.run(async_main())


if __name__ == "__main__":
    main()
