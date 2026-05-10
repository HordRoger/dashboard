import pandas as pd

from bot.strategies.base import SignalType
from bot.strategies.ma_crossover import MACrossoverStrategy


def make_candles(closes):
    return pd.DataFrame(
        {
            "timestamp": range(len(closes)),
            "open": closes,
            "high": closes,
            "low": closes,
            "close": closes,
            "volume": [1.0] * len(closes),
        }
    )


def test_hold_signal():
    strategy = MACrossoverStrategy(fast_period=2, slow_period=3)
    candles = make_candles([10.0, 10.0, 10.0, 10.0, 10.0])

    signal = strategy.generate_signal(candles)

    assert signal.action == SignalType.HOLD


def test_buy_signal():
    strategy = MACrossoverStrategy(fast_period=2, slow_period=3)
    candles = make_candles([10.0, 10.0, 10.0, 10.0, 20.0])

    signal = strategy.generate_signal(candles)

    assert signal.action == SignalType.BUY


def test_sell_signal():
    strategy = MACrossoverStrategy(fast_period=2, slow_period=3)
    candles = make_candles([20.0, 20.0, 20.0, 20.0, 10.0])

    signal = strategy.generate_signal(candles)

    assert signal.action == SignalType.SELL
