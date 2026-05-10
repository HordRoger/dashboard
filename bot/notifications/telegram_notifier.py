from __future__ import annotations

import asyncio
import json
import logging
import urllib.request

logger = logging.getLogger(__name__)


class TelegramNotifier:
    def __init__(self, token: str, chat_id: str) -> None:
        self.token = token
        self.chat_id = chat_id

    async def send(self, text: str) -> None:
        def post_message() -> None:
            url = f"https://api.telegram.org/bot{self.token}/sendMessage"
            payload = json.dumps({"chat_id": self.chat_id, "text": text}).encode("utf-8")
            request = urllib.request.Request(
                url,
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            with urllib.request.urlopen(request, timeout=10):
                pass

        try:
            await asyncio.to_thread(post_message)
        except Exception as e:
            logger.error(f"Failed to send Telegram notification: {e}")
