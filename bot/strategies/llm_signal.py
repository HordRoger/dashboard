from __future__ import annotations

import logging
from typing import Any

import ollama
import pandas as pd
import pandas_ta as ta

from bot.strategies.base import Signal, SignalType, Strategy

logger = logging.getLogger(__name__)


class LLMSignalStrategy(Strategy):
    def __init__(
        self,
        model: str = "qwen35-9b-q4-32k",
        ollama_url: str = "http://127.0.0.1:11434",
        lookback: int = 10,
        temperature: float = 0.1,
    ) -> None:
        if lookback <= 0:
            raise ValueError("lookback must be greater than zero")

        self.model = model
        self.ollama_url = ollama_url
        self.lookback = lookback
        self.temperature = temperature
        self.client = self._create_client()

    def generate_signal(self, df: pd.DataFrame) -> Signal:
        try:
            prompt = self._build_prompt_with_indicators(df)
        except Exception:
            logger.exception("Failed to calculate technical indicators; using base prompt")
            prompt = self._build_prompt(df)

        try:
            response = self.client.chat(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                options={"temperature": self.temperature},
            )
        except Exception as exc:
            return Signal(SignalType.HOLD, confidence=0.0, reason=f"ollama_error: {exc}")

        content = self._extract_content(response)
        action = self._parse_action(content)
        return Signal(action, confidence=0.0, reason="llm_signal")

    def _create_client(self) -> ollama.Client:
        try:
            return ollama.Client(host=self.ollama_url, timeout=30)
        except TypeError:
            return ollama.Client(host=self.ollama_url)

    def _build_prompt(self, df: pd.DataFrame) -> str:
        recent = df.tail(self.lookback)
        lines = ["timestamp | open | high | low | close | volume"]

        for index, candle in recent.iterrows():
            timestamp = candle["timestamp"] if "timestamp" in recent.columns else index
            lines.append(
                " | ".join(
                    [
                        str(timestamp),
                        self._format_value(candle.get("open")),
                        self._format_value(candle.get("high")),
                        self._format_value(candle.get("low")),
                        self._format_value(candle.get("close")),
                        self._format_value(candle.get("volume")),
                    ]
                )
            )

        last_change_pct = self._last_candle_change_pct(recent)
        return (
            f"Sei un trader crypto. Analizza i seguenti ultimi {self.lookback} "
            "candles OHLCV di BTC/USDT (1h):\n\n"
            f"{chr(10).join(lines)}\n\n"
            f"Variazione ultimo candle: {last_change_pct:+.2f}%\n\n"
            "Rispondi con UNA SOLA PAROLA: BUY, SELL o HOLD."
        )

    def _build_prompt_with_indicators(self, df: pd.DataFrame) -> str:
        rsi_val = self._calculate_rsi(df)
        macd_val, macd_sig, macd_hist = self._calculate_macd(df)
        bb_upper, bb_mid, bb_lower, bb_pct = self._calculate_bbands(df)

        recent = df.tail(self.lookback)
        candle_lines = [
            "timestamp            | close    | volume",
            "---------------------|----------|----------",
        ]

        for index, candle in recent.iterrows():
            timestamp = candle["timestamp"] if "timestamp" in recent.columns else index
            candle_lines.append(
                " | ".join(
                    [
                        str(timestamp),
                        self._format_value(candle.get("close")),
                        self._format_value(candle.get("volume")),
                    ]
                )
            )

        indicator_lines = self._build_indicator_lines(
            rsi_val=rsi_val,
            macd_val=macd_val,
            macd_sig=macd_sig,
            macd_hist=macd_hist,
            bb_upper=bb_upper,
            bb_mid=bb_mid,
            bb_lower=bb_lower,
            bb_pct=bb_pct,
        )

        sections = [
            "Sei un trader crypto. Analizza BTC/USDT (1h timeframe).",
            f"## Ultimi {self.lookback} candles OHLCV\n" + "\n".join(candle_lines),
        ]

        if indicator_lines:
            sections.append(
                "## Indicatori tecnici (calcolati su tutta la storia disponibile)\n"
                + "\n".join(indicator_lines)
            )

        sections.append(
            "## Decisione\n"
            "Considerando gli indicatori tecnici, il momentum e il contesto di mercato:\n"
            "Rispondi con UNA SOLA PAROLA: BUY, SELL o HOLD."
        )
        return "\n\n".join(sections)

    @staticmethod
    def _calculate_rsi(df: pd.DataFrame) -> float | None:
        rsi = ta.rsi(df["close"], length=14)
        return LLMSignalStrategy._round_last_value(rsi, digits=1)

    @staticmethod
    def _calculate_macd(df: pd.DataFrame) -> tuple[float | None, float | None, float | None]:
        macd_df = ta.macd(df["close"], fast=12, slow=26, signal=9)
        if macd_df is None or len(macd_df.columns) < 3:
            return None, None, None

        return (
            LLMSignalStrategy._round_last_value(macd_df.iloc[:, 0], digits=2),
            LLMSignalStrategy._round_last_value(macd_df.iloc[:, 1], digits=2),
            LLMSignalStrategy._round_last_value(macd_df.iloc[:, 2], digits=2),
        )

    @staticmethod
    def _calculate_bbands(
        df: pd.DataFrame,
    ) -> tuple[float | None, float | None, float | None, float | None]:
        bb = ta.bbands(df["close"], length=20, std=2)  # type: ignore[arg-type]  # pandas_ta stub wrong
        if bb is None or len(bb.columns) < 3:
            return None, None, None, None

        bb_pct = (
            LLMSignalStrategy._round_last_value(bb.iloc[:, 4], digits=3)
            if bb.shape[1] > 4
            else None
        )
        return (
            LLMSignalStrategy._round_last_value(bb.iloc[:, 0], digits=2),
            LLMSignalStrategy._round_last_value(bb.iloc[:, 1], digits=2),
            LLMSignalStrategy._round_last_value(bb.iloc[:, 2], digits=2),
            bb_pct,
        )

    @staticmethod
    def _build_indicator_lines(
        *,
        rsi_val: float | None,
        macd_val: float | None,
        macd_sig: float | None,
        macd_hist: float | None,
        bb_upper: float | None,
        bb_mid: float | None,
        bb_lower: float | None,
        bb_pct: float | None,
    ) -> list[str]:
        indicator_lines = []

        if rsi_val is not None:
            rsi_context = ""
            if rsi_val > 70:
                rsi_context = " - ipercomprato >70"
            elif rsi_val < 30:
                rsi_context = " - ipervenduto <30"
            indicator_lines.append(f"- RSI(14): {rsi_val}{rsi_context}")

        if macd_val is not None and macd_sig is not None and macd_hist is not None:
            macd_context = " - bullish" if macd_hist > 0 else " - bearish"
            indicator_lines.append(
                f"- MACD: {macd_val} | Signal: {macd_sig} | Histogram: {macd_hist}{macd_context}"
            )

        if bb_upper is not None and bb_mid is not None and bb_lower is not None:
            indicator_lines.append(
                f"- Bollinger Bands: Upper={bb_upper} Mid={bb_mid} Lower={bb_lower}"
            )
            bb_context = "nella banda centrale"
            if bb_pct is not None and bb_pct > 0.8:
                bb_context = "vicino all'upper (pressione vendita)"
            elif bb_pct is not None and bb_pct < 0.2:
                bb_context = "vicino al lower (possibile rimbalzo)"
            indicator_lines.append(f"  Close rispetto alle bande: {bb_context}")

        return indicator_lines

    @staticmethod
    def _round_last_value(values: pd.Series, digits: int) -> float | None:
        if values is None or values.iloc[-1:].isna().all():
            return None

        value = values.iloc[-1]
        if pd.isna(value):
            return None
        return round(float(value), digits)

    @staticmethod
    def _format_value(value: Any) -> str:
        if pd.isna(value):
            return "nan"
        if isinstance(value, (int, float)):
            return f"{float(value):.8g}"
        return str(value)

    @staticmethod
    def _last_candle_change_pct(df: pd.DataFrame) -> float:
        if df.empty:
            return 0.0

        last = df.iloc[-1]
        raw_open = last.get("open")
        raw_close = last.get("close")
        open_price = pd.to_numeric(
            raw_open if raw_open is not None else float("nan"),
            errors="coerce",
        )
        close_price = pd.to_numeric(
            raw_close if raw_close is not None else float("nan"),
            errors="coerce",
        )
        if pd.isna(open_price) or pd.isna(close_price) or float(open_price) == 0.0:
            return 0.0

        return (float(close_price) - float(open_price)) / float(open_price) * 100.0

    @staticmethod
    def _extract_content(response: Any) -> str:
        if isinstance(response, str):
            return response

        if isinstance(response, dict):
            message = response.get("message", {})
            if isinstance(message, dict):
                return str(message.get("content", ""))
            return str(getattr(message, "content", ""))

        message = getattr(response, "message", None)
        if isinstance(message, dict):
            return str(message.get("content", ""))
        if message is not None:
            return str(getattr(message, "content", ""))

        return str(response)

    @staticmethod
    def _parse_action(text: str) -> SignalType:
        normalized = text.upper()
        if "BUY" in normalized:
            return SignalType.BUY
        if "SELL" in normalized:
            return SignalType.SELL
        return SignalType.HOLD
