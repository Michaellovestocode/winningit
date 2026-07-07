"""
Wraps ccxt for Bybit USDT perpetual swaps (linear contracts).
Signal-only bot -> we only ever call public/market-data endpoints.
No trading keys are required unless you later add auto-execution.

Note: Bybit categorizes USDT perpetuals as "swap" (not "future" like Binance),
and the unified ccxt symbol format for perpetuals is "BTC/USDT:USDT".
"""
import ccxt
import pandas as pd
from bot.config import Config


class ExchangeClient:
    def __init__(self):
        self.exchange = ccxt.bybit({
            "apiKey": Config.BYBIT_API_KEY or None,
            "secret": Config.BYBIT_API_SECRET or None,
            "enableRateLimit": True,
            "options": {
                "defaultType": "swap",       # perpetual swaps, not spot
                "defaultSubType": "linear",  # USDT-margined (linear), not inverse/coin-margined
            },
        })

    def fetch_ohlcv_df(self, symbol: str, timeframe: str, limit: int = 300) -> pd.DataFrame:
        """Fetch OHLCV candles and return as a clean DataFrame."""
        raw = self.exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
        df = pd.DataFrame(raw, columns=["timestamp", "open", "high", "low", "close", "volume"])
        df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
        df.set_index("timestamp", inplace=True)
        return df

    def fetch_funding_rate(self, symbol: str) -> float:
        """Current funding rate — positive means longs pay shorts (crowded long)."""
        data = self.exchange.fetch_funding_rate(symbol)
        return float(data["fundingRate"]) if data.get("fundingRate") is not None else 0.0

    def fetch_open_interest(self, symbol: str) -> float:
        """Current open interest in contracts — used to confirm trend strength."""
        data = self.exchange.fetch_open_interest(symbol)
        return float(data["openInterestAmount"]) if data.get("openInterestAmount") is not None else 0.0

    def fetch_last_price(self, symbol: str) -> float:
        ticker = self.exchange.fetch_ticker(symbol)
        return float(ticker["last"])
