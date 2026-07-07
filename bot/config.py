"""
Centralized config loader. Reads from .env so nothing sensitive is hardcoded.
"""
import os
from dotenv import load_dotenv

load_dotenv()


def _get_float(key: str, default: float) -> float:
    val = os.getenv(key)
    return float(val) if val else default


def _get_int(key: str, default: int) -> int:
    val = os.getenv(key)
    return int(val) if val else default


class Config:
    # Telegram
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

    # Exchange
    BYBIT_API_KEY = os.getenv("BYBIT_API_KEY", "")
    BYBIT_API_SECRET = os.getenv("BYBIT_API_SECRET", "")

    # Market — Bybit perpetual swap symbol format is "BTC/USDT:USDT"
    SYMBOL = os.getenv("SYMBOL", "BTC/USDT:USDT")
    TREND_TIMEFRAME = os.getenv("TREND_TIMEFRAME", "4h")
    ENTRY_TIMEFRAME = os.getenv("ENTRY_TIMEFRAME", "1h")

    # Risk
    RISK_PER_TRADE_PCT = _get_float("RISK_PER_TRADE_PCT", 1.0)
    MIN_RR_RATIO = _get_float("MIN_RR_RATIO", 2.0)
    MAX_SUGGESTED_LEVERAGE = _get_int("MAX_SUGGESTED_LEVERAGE", 5)
    ATR_STOP_MULTIPLIER = _get_float("ATR_STOP_MULTIPLIER", 1.5)

    # Polling
    CHECK_INTERVAL_SECONDS = _get_int("CHECK_INTERVAL_SECONDS", 300)

    @classmethod
    def validate(cls):
        missing = []
        if not cls.TELEGRAM_BOT_TOKEN:
            missing.append("TELEGRAM_BOT_TOKEN")
        if not cls.TELEGRAM_CHAT_ID:
            missing.append("TELEGRAM_CHAT_ID")
        if missing:
            raise EnvironmentError(
                f"Missing required environment variables: {', '.join(missing)}. "
                f"Copy .env.example to .env and fill these in."
            )
