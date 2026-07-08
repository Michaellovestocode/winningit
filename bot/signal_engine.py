"""
Signal engine: combines higher-timeframe trend, entry-timeframe momentum,
funding rate (crowding), and open interest (trend confirmation) into a
single LONG / SHORT /NONE decision with a confidence score.

Improved version:
- Uses MACD position instead of requiring an exact crossover candle.
- Scores RSI independently.
- Funding rate and Open Interest are bonus confirmations.
"""

from dataclasses import dataclass
from typing import Optional
import pandas as pd

from bot.indicators import add_trend_indicators, add_entry_indicators


@dataclass
class SignalResult:
    direction: Optional[str]
    confidence: float
    reasons: list
    entry_price: float
    atr: float


def get_trend_bias(trend_df: pd.DataFrame) -> str:
    """Determine higher timeframe trend using EMA50/EMA200 + ADX."""
    df = add_trend_indicators(trend_df)
    last = df.iloc[-1]

    if pd.isna(last["ema_slow"]) or pd.isna(last["adx"]):
        return "NEUTRAL"

    if last["adx"] < 20:
        return "NEUTRAL"

    if last["ema_fast"] > last["ema_slow"]:
        return "BULLISH"

    if last["ema_fast"] < last["ema_slow"]:
        return "BEARISH"

    return "NEUTRAL"


def evaluate_signal(
    entry_df: pd.DataFrame,
    trend_df: pd.DataFrame,
    funding_rate: float,
    open_interest_series: pd.Series,
) -> SignalResult:

    reasons = []

    df = add_entry_indicators(entry_df)

    last = df.iloc[-1]

    entry_price = float(last["close"])
    atr = float(last["atr"]) if not pd.isna(last["atr"]) else 0.0

    trend_bias = get_trend_bias(trend_df)
    reasons.append(f"Trend bias ({trend_bias})")

    if trend_bias == "NEUTRAL" or atr == 0:
        return SignalResult(
            None,
            0.0,
            ["No clear trend / insufficient data"],
            entry_price,
            atr,
        )

    rsi = float(last["rsi"])

    macd = float(last["macd"])
    macd_signal = float(last["macd_signal"])

    macd_bullish = macd > macd_signal
    macd_bearish = macd < macd_signal

    score = 0
    max_score = 5

    direction = None

    # ----------------------------------------------------
    # LONG
    # ----------------------------------------------------

    if trend_bias == "BULLISH":

        direction = "LONG"

        # Trend
        score += 1
        reasons.append("Higher timeframe bullish trend")

        # MACD
        if macd_bullish:
            score += 1
            reasons.append("MACD above signal line")

        # RSI
        if rsi < 70:
            score += 1
            reasons.append(f"RSI healthy ({rsi:.1f})")

        # Funding (bonus)
        if funding_rate < 0.0005:
            score += 1
            reasons.append(f"Healthy funding ({funding_rate:.4%})")

        # Open Interest (bonus)
        if (
            len(open_interest_series) >= 2
            and open_interest_series.iloc[-1] > open_interest_series.iloc[-2]
        ):
            score += 1
            reasons.append("Open interest rising")

    # ----------------------------------------------------
    # SHORT
    # ----------------------------------------------------

    elif trend_bias == "BEARISH":

        direction = "SHORT"

        # Trend
        score += 1
        reasons.append("Higher timeframe bearish trend")

        # MACD
        if macd_bearish:
            score += 1
            reasons.append("MACD below signal line")

        # RSI
        if rsi > 30:
            score += 1
            reasons.append(f"RSI healthy ({rsi:.1f})")

        # Funding (bonus)
        if funding_rate > -0.0005:
            score += 1
            reasons.append(f"Healthy funding ({funding_rate:.4%})")

        # Open Interest (bonus)
        if (
            len(open_interest_series) >= 2
            and open_interest_series.iloc[-1] > open_interest_series.iloc[-2]
        ):
            score += 1
            reasons.append("Open interest rising")

    confidence = score / max_score

    # Require at least 3 confirmations out of 5
    if score < 3:
        reasons.append("Not enough confirmation to fire")
        return SignalResult(
            None,
            confidence,
            reasons,
            entry_price,
            atr,
        )

    return SignalResult(
        direction,
        confidence,
        reasons,
        entry_price,
        atr,
    )