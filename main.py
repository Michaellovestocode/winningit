"""
Main loop: fetches data, evaluates the signal, builds a trade plan,
and pushes an alert to Telegram if/when a valid signal fires.

Run with: python main.py
Deploy on VPS via the included systemd service (see deploy/btc-signal-bot.service).
"""
import asyncio
import logging
import pandas as pd

from bot.config import Config
from bot.exchange_client import ExchangeClient
from bot.signal_engine import evaluate_signal
from bot.risk import build_trade_plan
from bot.telegram_alert import format_signal_message, send_telegram_alert

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("btc_signal_bot")

# Prevents duplicate alerts firing every loop for the same setup
_last_direction_fired = None


async def run_once(exchange: ExchangeClient):
    global _last_direction_fired

    symbol = Config.SYMBOL
    entry_df = exchange.fetch_ohlcv_df(symbol, Config.ENTRY_TIMEFRAME, limit=300)
    trend_df = exchange.fetch_ohlcv_df(symbol, Config.TREND_TIMEFRAME, limit=300)
    funding_rate = exchange.fetch_funding_rate(symbol)

    # Open interest history: ccxt's fetch_open_interest gives current snapshot only,
    # so we build a tiny rolling series in memory across loop iterations.
    current_oi = exchange.fetch_open_interest(symbol)
    if not hasattr(run_once, "_oi_history"):
        run_once._oi_history = []
    run_once._oi_history.append(current_oi)
    run_once._oi_history = run_once._oi_history[-10:]  # keep last 10 readings
    oi_series = pd.Series(run_once._oi_history)

    result = evaluate_signal(entry_df, trend_df, funding_rate, oi_series)

    log.info(
    f"Direction={result.direction} | "
    f"Confidence={result.confidence:.0%} | "
    f"Reasons={' | '.join(result.reasons)}"
)

    if result.direction is None:
        log.info(f"No signal. Confidence={result.confidence:.0%} | {result.reasons[-1]}")
        return

    if result.direction == _last_direction_fired:
        log.info(f"{result.direction} signal repeated — already alerted, skipping duplicate.")
        return

    plan = build_trade_plan(result.direction, result.entry_price, result.atr)
    if plan is None:
        return

    message = format_signal_message(symbol, plan, result.confidence, result.reasons)
    await send_telegram_alert(message)
    log.info(f"Alert sent: {result.direction} @ {result.entry_price}")

    _last_direction_fired = result.direction


async def main():
    Config.validate()
    exchange = ExchangeClient()
    log.info(f"Starting BTC perpetual signal bot | {Config.SYMBOL} | "
              f"trend={Config.TREND_TIMEFRAME} entry={Config.ENTRY_TIMEFRAME}")

    while True:
        try:
            await run_once(exchange)
        except Exception as e:
            log.exception(f"Error in main loop: {e}")

        await asyncio.sleep(Config.CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    asyncio.run(main())
