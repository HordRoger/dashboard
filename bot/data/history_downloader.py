from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CANDLE_COLUMNS = ["timestamp", "open", "high", "low", "close", "volume"]


def parse_iso_to_ms(value: str) -> int:
    for date_format in ("%Y-%m-%d", "%Y-%m-%dT%H:%M:%S"):
        try:
            parsed = datetime.strptime(value, date_format)
        except ValueError:
            continue
        return int(parsed.replace(tzinfo=timezone.utc).timestamp() * 1000)

    raise ValueError("Expected date format YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS")


async def fetch_candles(
    client: Any,
    symbol: str,
    timeframe: str,
    since_ms: int,
    until_ms: int,
    limit_per_request: int = 1000,
) -> list[dict[str, Any]]:
    if limit_per_request <= 0:
        raise ValueError("limit_per_request must be greater than zero")

    candles: list[dict[str, Any]] = []
    seen_timestamps: set[int] = set()
    current_since_ms = since_ms

    while current_since_ms <= until_ms:
        batch = await client.fetch_ohlcv(
            symbol,
            timeframe,
            since=current_since_ms,
            limit=limit_per_request,
        )
        if not batch:
            break

        last_candle_ts = int(batch[-1][0])
        for raw_candle in batch:
            timestamp = int(raw_candle[0])
            if timestamp < since_ms or timestamp > until_ms or timestamp in seen_timestamps:
                continue

            candles.append(
                {
                    "timestamp": timestamp,
                    "open": float(raw_candle[1]),
                    "high": float(raw_candle[2]),
                    "low": float(raw_candle[3]),
                    "close": float(raw_candle[4]),
                    "volume": float(raw_candle[5]),
                }
            )
            seen_timestamps.add(timestamp)

        if last_candle_ts >= until_ms:
            break

        next_since_ms = last_candle_ts + 1
        if next_since_ms <= current_since_ms:
            break
        current_since_ms = next_since_ms

    return sorted(candles, key=lambda candle: candle["timestamp"])


def write_csv(candles: list[dict[str, Any]], output_path: str | Path) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CANDLE_COLUMNS)
        writer.writeheader()
        for candle in candles:
            writer.writerow({column: candle[column] for column in CANDLE_COLUMNS})
