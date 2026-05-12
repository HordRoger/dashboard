from __future__ import annotations

from collections import Counter
from math import ceil

import pandas as pd

from bot.strategies.base import Signal, SignalType, Strategy


class EnsembleStrategy(Strategy):
    def __init__(self, strategies: list[Strategy], min_agreement: float = 0.5) -> None:
        if not isinstance(strategies, list):
            raise ValueError("strategies must be a list")
        for strategy in strategies:
            if not isinstance(strategy, Strategy):
                raise ValueError(
                    "Each element in strategies must be a Strategy instance, got "
                    f"{type(strategy).__name__}"
                )
        if not isinstance(min_agreement, (int, float)) or not (0 < min_agreement <= 1):
            raise ValueError("min_agreement must be a float between 0 and 1")

        self.strategies = strategies
        self.min_agreement = float(min_agreement)

    def generate_signal(self, candles: pd.DataFrame) -> Signal:
        if not self.strategies:
            return Signal(SignalType.HOLD, 1.0, "no strategies")

        signals = [strategy.generate_signal(candles) for strategy in self.strategies]
        votes = Counter(signal.action for signal in signals)
        n_strategies = len(self.strategies)
        required_votes = ceil(self.min_agreement * n_strategies)
        max_votes = max(votes.values())
        winners = [action for action, n_votes in votes.items() if n_votes == max_votes]

        if len(winners) != 1 or max_votes < required_votes:
            return Signal(SignalType.HOLD, 0.0, f"ensemble {max_votes}/{n_strategies}")

        winning_action = winners[0]
        winning_signals = [signal for signal in signals if signal.action == winning_action]
        confidence = sum(signal.confidence for signal in winning_signals) / len(winning_signals)

        return Signal(winning_action, confidence, f"ensemble {max_votes}/{n_strategies}")
