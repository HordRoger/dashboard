import pandas as pd

from bot.strategies.base import SignalType
from bot.strategies.mean_reversion import MeanReversionStrategy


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


def test_hold_with_insufficient_candles():
    strategy = MeanReversionStrategy()
    candles = make_candles([100.0] * 20)

    signal = strategy.generate_signal(candles)

    assert signal.action == SignalType.HOLD
    assert signal.reason == "not_enough_candles"


def test_hold_signal_in_band():
    strategy = MeanReversionStrategy()
    candles = make_candles([100, 101, 99, 100, 102, 98, 100, 101, 99, 100] * 3)

    signal = strategy.generate_signal(candles)

    assert signal.action == SignalType.HOLD
    assert signal.reason == "no_signal"


def test_buy_signal():
    strategy = MeanReversionStrategy()
    candles = make_candles(
        [
            100,
            99,
            98,
            99,
            97,
            96,
            95,
            96,
            94,
            93,
            92,
            93,
            91,
            90,
            89,
            90,
            88,
            87,
            86,
            87,
            85,
            84,
            83,
            84,
            82,
            81,
            80,
            81,
            79,
            78,
            60,
        ]
    )

    signal = strategy.generate_signal(candles)

    assert signal.action == SignalType.BUY
    assert signal.confidence > 0.5
    assert signal.reason == "bb_lower_band_oversold"


def test_sell_signal():
    strategy = MeanReversionStrategy()
    candles = make_candles(
        [
            100,
            101,
            102,
            101,
            103,
            104,
            105,
            104,
            106,
            107,
            108,
            107,
            109,
            110,
            111,
            110,
            112,
            113,
            114,
            113,
            115,
            116,
            117,
            116,
            118,
            119,
            120,
            119,
            121,
            122,
            140,
        ]
    )

    signal = strategy.generate_signal(candles)

    assert signal.action == SignalType.SELL
    assert signal.confidence > 0.5
    assert signal.reason == "bb_upper_band_overbought"


def test_hold_when_bb_breach_but_rsi_neutral():
    strategy = MeanReversionStrategy()
    candles = make_candles([100, 105, 98, 104, 99, 103, 97, 102, 98, 101] * 2 + [84.5])

    signal = strategy.generate_signal(candles)

    assert signal.action == SignalType.HOLD
    assert signal.reason == "no_signal"
