from __future__ import annotations

import pandas as pd

try:
    import pandas_ta as ta
except ModuleNotFoundError:
    ta = None  # type: ignore[assignment]  # pandas_ta optional; None used as sentinel


def ema(series: pd.Series, period: int) -> pd.Series:
    if period <= 0:
        raise ValueError("period must be greater than zero")
    numeric = pd.to_numeric(series, errors="coerce")
    if ta is not None:
        return ta.ema(numeric, length=period)
    return numeric.ewm(span=period, adjust=False).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    numeric = pd.to_numeric(series, errors="coerce")
    if ta is not None:
        return ta.rsi(numeric, length=period)

    delta = numeric.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = (-delta.clip(upper=0)).rolling(period).mean()
    rs = gain / loss.replace(0, pd.NA)
    return 100 - (100 / (1 + rs))


def macd(series: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    numeric = pd.to_numeric(series, errors="coerce")
    if ta is not None:
        return ta.macd(numeric, fast=fast, slow=slow, signal=signal)

    macd_line = ema(numeric, fast) - ema(numeric, slow)
    signal_line = ema(macd_line, signal)
    histogram = macd_line - signal_line
    return pd.DataFrame({"MACD": macd_line, "MACDs": signal_line, "MACDh": histogram})


def bollinger_bands(series: pd.Series, period: int = 20, std: float = 2.0) -> pd.DataFrame:
    numeric = pd.to_numeric(series, errors="coerce")
    if ta is not None:
        return ta.bbands(numeric, length=period, std=std)  # type: ignore[arg-type]  # pandas_ta stub wrong

    middle = numeric.rolling(period).mean()
    deviation = numeric.rolling(period).std()
    return pd.DataFrame(
        {
            "BBL": middle - std * deviation,
            "BBM": middle,
            "BBU": middle + std * deviation,
        }
    )
