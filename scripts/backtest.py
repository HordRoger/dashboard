from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from bot.config.settings import load_settings  # noqa: E402
from bot.core.backtest_result import BacktestResult  # noqa: E402
from bot.data.backtest_runner import (  # noqa: E402
    build_strategy,
    load_candles_from_csv,
    run_backtest,
)


def json_ready(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [json_ready(item) for item in value]
    if hasattr(value, "item"):
        return value.item()
    return value


def result_to_payload(result: BacktestResult) -> dict[str, Any]:
    return {
        "final_balance_usdt": result.final_balance_usdt,
        "final_position": result.final_position,
        "total_return_pct": result.total_return_pct,
        "num_trades": result.num_trades,
        "sharpe_ratio": result.sharpe_ratio,
        "max_drawdown_pct": result.max_drawdown_pct,
        "equity_curve": result.equity_curve,
        "trades": result.trades,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a backtest on historical OHLCV CSV data")
    parser.add_argument("--config", default="config.yaml", help="Path to YAML config")
    parser.add_argument("--csv", required=True, help="Path to OHLCV CSV data")
    parser.add_argument("--strategy", help="Override configured strategy name")
    parser.add_argument("--export-json", help="Path to export JSON backtest result")
    args = parser.parse_args()

    candles = load_candles_from_csv(args.csv)
    settings = load_settings(args.config)

    if args.strategy:
        settings.strategy.name = args.strategy

    strategy = build_strategy(settings.strategy.name, settings.strategy.params)
    result = run_backtest(
        candles,
        strategy,
        initial_balance=settings.paper_trading.initial_balance_usdt,
        order_fraction=settings.order_fraction,
    )
    print(result.summary())

    if args.export_json:
        export_path = Path(args.export_json)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        export_path.write_text(
            json.dumps(json_ready(result_to_payload(result)), indent=2),
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
