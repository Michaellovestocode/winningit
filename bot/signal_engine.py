"""
Signal engine: combines higher-timeframe trend, entry-timeframe momentum,
funding rate (crowding), and open interest (trend confirmation) into a
single LONG / SHORT / NONE decision with a confidence score.

Philosophy: only fire when multiple independent signals agree. This trades
signal frequency for signal quality on purpose.
"""
from dataclasses import dataclass
from typing import Optional
import pandas as pd

from bot.indicators import add_trend_indicators, add_entry_indicators


@dataclass
class SignalResult:
    direction: Optional[str]   # "LONG", "SHORT", or None
    confidence: float          # 0-1
    reasons: list
    entry_price: float
    atr: float


def get_trend_bias(trend_df: pd.DataFrame) -> str:
    """Uses EMA50/200 + ADX on the higher timeframe to determine trend direction/strength."""
    df = add_trend_indicators(trend_df)
    last = df.iloc[-1]

    if pd.isna(last["ema_slow"]) or pd.isna(last["adx"]):
        return "NEUTRAL"

    strong_trend = last["adx"] > 20

    if last["ema_fast"] > last["ema_slow"] and strong_trend:
        return "BULLISH"
    elif last["ema_fast"] < last["ema_slow"] and strong_trend:
        return "BEARISH"
    return "NEUTRAL"


def evaluate_signal(entry_df: pd.DataFrame, trend_df: pd.DataFrame,
                     funding_rate: float, open_interest_series: pd.Series) -> SignalResult:
    """
    entry_df: OHLCV on the entry timeframe (e.g. 1h)
    trend_df: OHLCV on the higher timeframe (e.g. 4h)
    funding_rate: current funding rate (decimal, e.g. 0.0006 = 0.06%)
    open_interest_series: recent OI values (rising/falling used for confirmation)
    """
    reasons = []
    df = add_entry_indicators(entry_df)
    last = df.iloc[-1]
    prev = df.iloc[-2]

    entry_price = float(last["close"])
    atr = float(last["atr"]) if not pd.isna(last["atr"]) else 0.0

    trend_bias = get_trend_bias(trend_df)
    reasons.append(f"Trend bias ({trend_bias})")

    if trend_bias == "NEUTRAL" or atr == 0:
        return SignalResult(None, 0.0, ["No clear trend / insufficient data"], entry_price, atr)

    # Momentum checks
    rsi = last["rsi"]
    macd_cross_up = prev["macd_hist"] < 0 and last["macd_hist"] > 0
    macd_cross_down = prev["macd_hist"] > 0 and last["macd_hist"] < 0

    score = 0
    max_score = 4  # trend, momentum, funding, OI

    direction = None
    if trend_bias == "BULLISH":
        direction = "LONG"
        score += 1
        if rsi < 65 and macd_cross_up:
            score += 1
            reasons.append("MACD bullish cross, RSI not overbought")
        if funding_rate < 0.0005:  # not overly crowded long
            score += 1
            reasons.append(f"Funding rate healthy ({funding_rate:.4%})")
        if len(open_interest_series) >= 2 and open_interest_series.iloc[-1] > open_interest_series.iloc[-2]:
            score += 1
            reasons.append("Open interest rising (trend confirmation)")

    elif trend_bias == "BEARISH":
        direction = "SHORT"
        score += 1
        if rsi > 35 and macd_cross_down:
            score += 1
            reasons.append("MACD bearish cross, RSI not oversold")
        if funding_rate > -0.0005:  # not overly crowded short
            score += 1
            reasons.append(f"Funding rate healthy ({funding_rate:.4%})")
        if len(open_interest_series) >= 2 and open_interest_series.iloc[-1] > open_interest_series.iloc[-2]:
            score += 1
            reasons.append("Open interest rising (trend confirmation)")

    confidence = score / max_score

    # Require at least trend + one confirming factor (i.e. 2/4) to fire at all
    if score < 2:
        return SignalResult(None, confidence, reasons + ["Not enough confirmation to fire"], entry_price, atr)

    return SignalResult(direction, confidence, reasons, entry_price, atr)
