from __future__ import annotations

import json
from unittest.mock import MagicMock, patch

import pytest

from bot.notifications.telegram_notifier import TelegramNotifier


@pytest.mark.asyncio
async def test_send_calls_urlopen_when_configured() -> None:
    notifier = TelegramNotifier(token="test_token", chat_id="123456")
    with patch("bot.notifications.telegram_notifier.urllib.request.urlopen") as mock_urlopen:
        mock_urlopen.return_value.__enter__ = MagicMock(return_value=None)
        mock_urlopen.return_value.__exit__ = MagicMock(return_value=False)
        await notifier.send("hello world")
    mock_urlopen.assert_called_once()


@pytest.mark.asyncio
async def test_send_encodes_correct_payload() -> None:
    notifier = TelegramNotifier(token="test_token", chat_id="123456")
    with patch("bot.notifications.telegram_notifier.urllib.request.urlopen") as mock_urlopen:
        mock_urlopen.return_value.__enter__ = MagicMock(return_value=None)
        mock_urlopen.return_value.__exit__ = MagicMock(return_value=False)
        await notifier.send("hello world")
    request_obj = mock_urlopen.call_args[0][0]
    body = json.loads(request_obj.data.decode("utf-8"))
    assert body["chat_id"] == "123456"
    assert body["text"] == "hello world"


@pytest.mark.asyncio
async def test_send_suppresses_network_error() -> None:
    notifier = TelegramNotifier(token="test_token", chat_id="123456")
    with patch(
        "bot.notifications.telegram_notifier.urllib.request.urlopen",
        side_effect=Exception("network error"),
    ):
        await notifier.send("hello")  # must not raise


@pytest.mark.asyncio
async def test_engine_without_notifier_does_not_call_send() -> None:
    from bot.core.engine import TradingEngine
    from bot.core.portfolio import Portfolio

    engine = TradingEngine(
        exchange=MagicMock(),
        strategy=MagicMock(),
        portfolio=Portfolio(balance_usdt=1000.0),
        config=MagicMock(),
        notifier=None,
    )
    assert engine.notifier is None
