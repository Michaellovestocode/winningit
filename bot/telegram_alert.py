"""
Sends formatted trade signal alerts to Telegram.
Uses the bot API directly via python-telegram-bot's async Bot class.
"""
from telegram import Bot
from telegram.constants import ParseMode
from bot.config import Config
from bot.risk import TradePlan


def format_signal_message(symbol: str, plan: TradePlan, confidence: float, reasons: list) -> str:
    direction_emoji = "🟢 LONG" if plan.direction == "LONG" else "🔴 SHORT"
    reasons_text = "\n".join(f"• {r}" for r in reasons)

    return (
        f"*{direction_emoji} — {symbol}*\n\n"
        f"Entry: `{plan.entry:,.2f}`\n"
        f"Stop Loss: `{plan.stop_loss:,.2f}`\n"
        f"Take Profit: `{plan.take_profit:,.2f}`\n"
        f"R:R Ratio: `1:{plan.rr_ratio:.1f}`\n"
        f"Suggested Leverage: `{plan.suggested_leverage}x` (max cap, not a recommendation to use max)\n"
        f"Confidence: `{confidence:.0%}`\n\n"
        f"*Reasons:*\n{reasons_text}\n\n"
        f"_This is not financial advice. Position sizing is your responsibility. "
        f"Always confirm risk per trade before entering._"
    )


async def send_telegram_alert(message: str):
    bot = Bot(token=Config.TELEGRAM_BOT_TOKEN)
    await bot.send_message(
        chat_id=Config.TELEGRAM_CHAT_ID,
        text=message,
        parse_mode=ParseMode.MARKDOWN,
    )
