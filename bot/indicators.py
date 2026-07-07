"""
Adds technical indicators to OHLCV dataframes.
Keeping this separate from signal logic makes it easy to add/swap indicators later.
"""
import pandas as pd
import pandas_ta as ta


def add_trend_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """EMA 50/200 + ADX for trend direction and strength (used on higher timeframe)."""
    df = df.copy()
    df["ema_fast"] = ta.ema(df["close"], length=50)
    df["ema_slow"] = ta.ema(df["close"], length=200)
    adx = ta.adx(df["high"], df["low"], df["close"], length=14)
    df["adx"] = adx["ADX_14"]
    return df


def add_entry_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """RSI, MACD, ATR, Bollinger width — used on the entry timeframe."""
    df = df.copy()
    df["rsi"] = ta.rsi(df["close"], length=14)

    macd = ta.macd(df["close"], fast=12, slow=26, signal=9)
    df["macd"] = macd["MACD_12_26_9"]
    df["macd_signal"] = macd["MACDs_12_26_9"]
    df["macd_hist"] = macd["MACDh_12_26_9"]

    df["atr"] = ta.atr(df["high"], df["low"], df["close"], length=14)

    bbands = ta.bbands(df["close"], length=20, std=2)
    # Column suffixes vary across pandas-ta versions (e.g. "BBU_20_2.0" vs "BBU_20_2.0_2.0"),
    # so match by prefix instead of a hardcoded exact name.
    upper_col = next(c for c in bbands.columns if c.startswith("BBU_"))
    lower_col = next(c for c in bbands.columns if c.startswith("BBL_"))
    df["bb_upper"] = bbands[upper_col]
    df["bb_lower"] = bbands[lower_col]
    df["bb_width"] = (df["bb_upper"] - df["bb_lower"]) / df["close"]

    return df
