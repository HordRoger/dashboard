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


def adx(ohlcv: pd.DataFrame, period: int = 14) -> pd.Series:
    """Compute Average Directional Index (ADX) using Wilder smoothing.

    Args:
        ohlcv: DataFrame with high, low, close columns.
        period: ADX period (default 14). Warm-up requires 2*period rows.

    Returns:
        Series of ADX values (NaN for rows with insufficient data).
    """
    if period <= 0:
        raise ValueError("period must be greater than zero")

    required_cols = {"high", "low", "close"}
    if not required_cols.issubset(ohlcv.columns):
        raise ValueError("ohlcv must contain high, low, close columns")

    high = pd.to_numeric(ohlcv["high"], errors="coerce")
    low = pd.to_numeric(ohlcv["low"], errors="coerce")
    close = pd.to_numeric(ohlcv["close"], errors="coerce")

    # Compute True Range (TR)
    tr1 = high - low
    tr2 = (high - close.shift(1)).abs()
    tr3 = (low - close.shift(1)).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    # Compute directional movements
    high_diff = high.diff()
    low_diff = -low.diff()

    plus_dm = pd.Series(0.0, index=high.index)
    minus_dm = pd.Series(0.0, index=high.index)

    # +DM: high_diff if > 0 and > low_diff, else 0
    plus_dm[high_diff > 0] = high_diff[high_diff > 0]
    plus_dm[plus_dm < minus_dm] = 0.0

    # -DM: low_diff if > 0 and > high_diff, else 0
    minus_dm[low_diff > 0] = low_diff[low_diff > 0]
    minus_dm[minus_dm < plus_dm] = 0.0

    # Wilder smoothing: 1st smoothed over period, then EMA-style
    plus_dm_smoothed = pd.Series(float("nan"), index=plus_dm.index, dtype="float64")
    minus_dm_smoothed = pd.Series(float("nan"), index=minus_dm.index, dtype="float64")
    tr_smoothed = pd.Series(float("nan"), index=tr.index, dtype="float64")

    # First smoothing: sum over period
    for i in range(period - 1, len(plus_dm)):
        plus_dm_smoothed.iloc[i] = plus_dm.iloc[i - period + 1 : i + 1].sum()
        minus_dm_smoothed.iloc[i] = minus_dm.iloc[i - period + 1 : i + 1].sum()
        tr_smoothed.iloc[i] = tr.iloc[i - period + 1 : i + 1].sum()

    # Wilder smoothing for subsequent values
    for i in range(period, len(plus_dm)):
        smoothed_pdm = plus_dm_smoothed.iloc[i - 1]
        smoothed_mdm = minus_dm_smoothed.iloc[i - 1]
        smoothed_tr = tr_smoothed.iloc[i - 1]
        plus_dm_smoothed.iloc[i] = smoothed_pdm - smoothed_pdm / period + plus_dm.iloc[i]
        minus_dm_smoothed.iloc[i] = smoothed_mdm - smoothed_mdm / period + minus_dm.iloc[i]
        tr_smoothed.iloc[i] = smoothed_tr - smoothed_tr / period + tr.iloc[i]

    # Compute directional indicators
    plus_di = 100 * (plus_dm_smoothed / tr_smoothed)
    minus_di = 100 * (minus_dm_smoothed / tr_smoothed)

    # Compute DX
    di_sum = plus_di + minus_di
    di_diff = (plus_di - minus_di).abs()
    dx = 100 * (di_diff / di_sum)

    # Compute ADX by smoothing DX over period (Wilder smoothing)
    adx_series = pd.Series(float("nan"), index=dx.index, dtype="float64")

    # First ADX: simple average of DX
    if len(dx) >= 2 * period - 1:
        adx_series.iloc[2 * period - 1] = dx.iloc[period : 2 * period].mean()

    # Subsequent ADX values: Wilder smoothing
    for i in range(2 * period, len(dx)):
        adx_series.iloc[i] = (
            adx_series.iloc[i - 1] - adx_series.iloc[i - 1] / period + dx.iloc[i]
        )

    return adx_series
