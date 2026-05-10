import pytest

from bot.core.backtest_result import BacktestResult
from bot.data.backtest_runner import build_strategy, load_candles_from_csv, run_backtest
from bot.strategies.ensemble import EnsembleStrategy
from bot.strategies.ma_crossover import MACrossoverStrategy
from bot.strategies.mean_reversion import MeanReversionStrategy


def write_candle_csv(path, closes):
    lines = ["timestamp,open,high,low,close,volume"]
    for index, close in enumerate(closes):
        lines.append(f"{index},{close},{close + 1},{close - 1},{close},10.0")
    path.write_text("\n".join(lines), encoding="utf-8")


def make_candles(closes):
    return [
        {
            "timestamp": index,
            "open": close,
            "high": close + 1.0,
            "low": close - 1.0,
            "close": close,
            "volume": 10.0,
        }
        for index, close in enumerate(closes)
    ]


def test_load_candles_from_csv(tmp_path):
    csv_path = tmp_path / "candles.csv"
    write_candle_csv(csv_path, [10.0, 11.0, 12.0, 13.0, 14.0])

    candles = load_candles_from_csv(csv_path)

    assert len(candles) == 5
    assert candles[0] == {
        "timestamp": 0,
        "open": 10.0,
        "high": 11.0,
        "low": 9.0,
        "close": 10.0,
        "volume": 10.0,
    }
    assert set(candles[0]) == {"timestamp", "open", "high", "low", "close", "volume"}


def test_build_strategy_ma_crossover():
    strategy = build_strategy("ma_crossover", {"fast_period": 5, "slow_period": 10})

    assert isinstance(strategy, MACrossoverStrategy)
    assert strategy.fast_period == 5
    assert strategy.slow_period == 10


def test_build_strategy_unknown_raises():
    with pytest.raises(ValueError):
        build_strategy("unknown", {})


def test_run_backtest_end_to_end():
    candles = make_candles([10.0, 10.0, 10.0, 10.0, 20.0, 25.0, 30.0, 20.0, 10.0])
    strategy = MACrossoverStrategy(fast_period=2, slow_period=3)

    result = run_backtest(candles, strategy, initial_balance=10000.0, order_fraction=0.10)

    assert isinstance(result, BacktestResult)
    assert result.num_trades >= 0
    assert len(result.equity_curve) == len(candles)


def test_build_strategy_ensemble():
    params = {
        "min_agreement": 0.6,
        "strategies": [
            {"name": "ma_crossover", "params": {"fast_period": 9, "slow_period": 21}},
            {"name": "mean_reversion", "params": {}},
        ],
    }
    strategy = build_strategy("ensemble", params)

    assert isinstance(strategy, EnsembleStrategy)
    assert len(strategy.strategies) == 2
    assert isinstance(strategy.strategies[0], MACrossoverStrategy)
    assert isinstance(strategy.strategies[1], MeanReversionStrategy)
    assert strategy.min_agreement == 0.6
