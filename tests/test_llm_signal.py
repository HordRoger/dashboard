from unittest.mock import patch

import pandas as pd

from bot.strategies.base import SignalType
from bot.strategies.llm_signal import LLMSignalStrategy


def make_candles() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "timestamp": range(12),
            "open": [100.0 + index for index in range(12)],
            "high": [101.0 + index for index in range(12)],
            "low": [99.0 + index for index in range(12)],
            "close": [100.5 + index for index in range(12)],
            "volume": [10.0 + index for index in range(12)],
        }
    )


def test_buy_signal():
    strategy = LLMSignalStrategy()

    with patch("ollama.Client.chat", return_value={"message": {"content": "BUY"}}):
        signal = strategy.generate_signal(make_candles())

    assert signal.action == SignalType.BUY


def test_sell_signal():
    strategy = LLMSignalStrategy()

    with patch(
        "ollama.Client.chat",
        return_value={"message": {"content": "Ho analizzato i dati: SELL"}},
    ):
        signal = strategy.generate_signal(make_candles())

    assert signal.action == SignalType.SELL


def test_hold_fallback():
    strategy = LLMSignalStrategy()

    with patch("ollama.Client.chat", return_value={"message": {"content": "Resterei neutrale"}}):
        signal = strategy.generate_signal(make_candles())

    assert signal.action == SignalType.HOLD


def test_ollama_error_fallback():
    strategy = LLMSignalStrategy()

    with patch("ollama.Client.chat", side_effect=Exception("connection failed")):
        signal = strategy.generate_signal(make_candles())

    assert signal.action == SignalType.HOLD
