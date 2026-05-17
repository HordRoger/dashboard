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
from bot.core.research_backtester import ResearchBacktester, ResearchBacktestResult  # noqa: E402
from bot.data.backtest_runner import (  # noqa: E402
    build_strategy,
    load_candles_from_csv,
)
from bot.strategies.domain import (  # noqa: E402
    CostAssumptions,
    RiskParams,
    StrategyConfig,
    StrategyFamily,
)


def json_ready(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [json_ready(item) for item in value]
    if hasattr(value, "item"):
        return value.item()
    return value


def result_to_payload_simple(result: BacktestResult) -> dict[str, Any]:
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


def result_to_payload_research(result: ResearchBacktestResult) -> dict[str, Any]:
    return {
        "gross_return_pct": result.gross_return_pct,
        "net_return_pct": result.net_return_pct,
        "total_fees_paid": result.total_fees_paid,
        "total_slippage_cost": result.total_slippage_cost,
        "turnover_ratio": result.turnover_ratio,
        "max_drawdown_pct": result.max_drawdown_pct,
        "annualized_volatility_pct": result.annualized_volatility_pct,
        "net_annualized_sharpe_ratio": result.net_annualized_sharpe_ratio,
        "num_trades": result.num_trades,
        "equity_curve": result.equity_curve,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a backtest on historical OHLCV CSV data")
    parser.add_argument("--config", default="config.yaml", help="Path to YAML config")
    parser.add_argument("--csv", required=True, help="Path to OHLCV CSV data")
    parser.add_argument("--strategy", help="Override configured strategy name")
    parser.add_argument(
        "--engine",
        choices=["research", "simple"],
        default="research",
        help="Backtest engine: research (cost-aware) or simple (naive)",
    )
    parser.add_argument("--export-json", help="Path to export JSON backtest result")
    args = parser.parse_args()

    candles = load_candles_from_csv(args.csv)
    settings = load_settings(args.config)

    if args.strategy:
        settings.strategy.name = args.strategy

    strategy = build_strategy(settings.strategy.name, settings.strategy.params)

    if args.engine == "research":
        # Build a StrategyConfig for ResearchBacktester
        risk_params = RiskParams()
        cost_assumptions = CostAssumptions()
        config = StrategyConfig(
            family=StrategyFamily.TIME_SERIES_MOMENTUM,
            risk_params=risk_params,
            cost_assumptions=cost_assumptions,
        )
        backtester = ResearchBacktester(
            strategy=strategy,
            config=config,
            initial_balance_usdt=settings.paper_trading.initial_balance_usdt,
            timeframe="1d",
        )
        result = backtester.run(candles)
        print(f"Gross Return: {result.gross_return_pct:.2f}%")
        print(f"Net Return: {result.net_return_pct:.2f}%")
        print(f"Total Fees Paid: {result.total_fees_paid:.2f} USDT")
        print(f"Total Slippage Cost: {result.total_slippage_cost:.2f} USDT")
        print(f"Turnover Ratio: {result.turnover_ratio:.4f}")
        print(f"Max Drawdown: {result.max_drawdown_pct:.2f}%")
        print(f"Annualized Volatility: {result.annualized_volatility_pct:.2f}%")
        print(f"Net Annualized Sharpe Ratio: {result.net_annualized_sharpe_ratio:.4f}")
        print(f"Number of Trades: {result.num_trades}")

        if args.export_json:
            export_path = Path(args.export_json)
            export_path.parent.mkdir(parents=True, exist_ok=True)
            export_path.write_text(
                json.dumps(json_ready(result_to_payload_research(result)), indent=2),
                encoding="utf-8",
            )
    else:
        # Simple engine (original naive backtester)
        from bot.data.backtest_runner import run_backtest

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
                json.dumps(json_ready(result_to_payload_simple(result)), indent=2),
                encoding="utf-8",
            )


if __name__ == "__main__":
    main()
