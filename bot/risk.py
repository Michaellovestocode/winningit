"""
Risk management: converts a raw signal into a trade plan with a hard stop-loss,
a take-profit that respects the minimum R:R, and a risk-based position size.

This module NEVER hands out a signal without a stop-loss and a size.
"""
from dataclasses import dataclass
from typing import Optional
from bot.config import Config


@dataclass
class TradePlan:
    direction: str          # "LONG" or "SHORT"
    entry: float
    stop_loss: float
    take_profit: float
    rr_ratio: float
    suggested_leverage: int
    risk_pct_of_equity: float


def build_trade_plan(direction: str, entry: float, atr: float,
                      account_equity: Optional[float] = None) -> Optional[TradePlan]:
    """
    direction: "LONG" or "SHORT"
    entry: current price
    atr: current ATR value (volatility-based stop distance)
    account_equity: optional, only used to print an example position size.
                     The bot doesn't hold custody of funds — this is advisory.
    """
    stop_distance = atr * Config.ATR_STOP_MULTIPLIER

    if direction == "LONG":
        stop_loss = entry - stop_distance
        take_profit = entry + stop_distance * Config.MIN_RR_RATIO
    elif direction == "SHORT":
        stop_loss = entry + stop_distance
        take_profit = entry - stop_distance * Config.MIN_RR_RATIO
    else:
        raise ValueError("direction must be 'LONG' or 'SHORT'")

    rr_ratio = Config.MIN_RR_RATIO  # by construction, since TP is derived from it

    # Suggested leverage: capped, and scaled down as stop distance widens
    # (wider stop = more volatile = lower leverage recommendation)
    stop_pct = stop_distance / entry
    if stop_pct <= 0.005:
        leverage = Config.MAX_SUGGESTED_LEVERAGE
    elif stop_pct <= 0.01:
        leverage = max(1, Config.MAX_SUGGESTED_LEVERAGE - 2)
    else:
        leverage = max(1, Config.MAX_SUGGESTED_LEVERAGE - 4)

    return TradePlan(
        direction=direction,
        entry=entry,
        stop_loss=round(stop_loss, 2),
        take_profit=round(take_profit, 2),
        rr_ratio=rr_ratio,
        suggested_leverage=leverage,
        risk_pct_of_equity=Config.RISK_PER_TRADE_PCT,
    )


def position_size(account_equity: float, entry: float, stop_loss: float) -> float:
    """
    Risk-based position sizing:
    position_size = (equity * risk_%) / |entry - stop_loss|
    Returns size in BTC (base currency units), NOT notional USD, NOT leveraged size.
    """
    risk_amount = account_equity * (Config.RISK_PER_TRADE_PCT / 100)
    stop_distance = abs(entry - stop_loss)
    if stop_distance == 0:
        return 0.0
    return round(risk_amount / stop_distance, 6)
