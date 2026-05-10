import pandas as pd
import pytest

from bot.strategies.base import Signal, SignalType, Strategy
from bot.strategies.ensemble import EnsembleStrategy


class StaticStrategy(Strategy):
    def __init__(self, signal: Signal) -> None:
        self.signal = signal

    def generate_signal(self, candles: pd.DataFrame) -> Signal:
        return self.signal


def test_empty():
    strategy = EnsembleStrategy([])

    signal = strategy.generate_signal(pd.DataFrame())

    assert signal.action == SignalType.HOLD
    assert signal.confidence == 1.0
    assert signal.reason == "no strategies"


def test_unanimous_buy():
    strategy = EnsembleStrategy(
        [
            StaticStrategy(Signal(SignalType.BUY, 0.6)),
            StaticStrategy(Signal(SignalType.BUY, 0.8)),
            StaticStrategy(Signal(SignalType.BUY, 1.0)),
        ]
    )

    signal = strategy.generate_signal(pd.DataFrame())

    assert signal.action == SignalType.BUY
    assert signal.confidence == pytest.approx(0.8)
    assert signal.reason == "ensemble 3/3"


def test_majority_sell():
    strategy = EnsembleStrategy(
        [
            StaticStrategy(Signal(SignalType.SELL, 0.7)),
            StaticStrategy(Signal(SignalType.SELL, 0.9)),
            StaticStrategy(Signal(SignalType.BUY, 1.0)),
        ]
    )

    signal = strategy.generate_signal(pd.DataFrame())

    assert signal.action == SignalType.SELL
    assert signal.confidence == pytest.approx(0.8)
    assert signal.reason == "ensemble 2/3"


def test_tie_hold():
    strategy = EnsembleStrategy(
        [
            StaticStrategy(Signal(SignalType.BUY, 0.8)),
            StaticStrategy(Signal(SignalType.SELL, 0.8)),
        ]
    )

    signal = strategy.generate_signal(pd.DataFrame())

    assert signal.action == SignalType.HOLD
    assert signal.reason == "ensemble 1/2"
