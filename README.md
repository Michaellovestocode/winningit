# BTC Perpetual Futures Signal Bot

Signal-only bot for BTC/USDT perpetual futures (Binance). Sends LONG/SHORT
alerts to Telegram with entry, stop-loss, take-profit, R:R, and suggested
leverage. No signal history is stored — no database, no dashboard.

## How it decides

1. **Trend** (4H by default): EMA50/200 + ADX determines bullish/bearish/neutral bias.
2. **Momentum** (1H by default): MACD cross + RSI confirms entry timing.
3. **Funding rate**: filters out signals when the market is already crowded
   in that direction (common pre-reversal condition).
4. **Open interest**: rising OI alongside price = healthier trend, used as
   a confirmation filter.

A signal only fires when trend + at least one other factor agree
(2 out of 4 possible confirmations, see `bot/signal_engine.py`). This is a
deliberate trade-off: fewer signals, higher quality.

## Risk management (non-negotiable, see `bot/risk.py`)

- Stop-loss is ATR-based (volatility-adjusted), never a flat %.
- Take-profit is derived from a minimum R:R ratio (default 1:2).
- Suggested leverage is capped and scales down as stop distance widens.
- Position sizing formula (if you want to compute size yourself):
  `size = (account_equity * risk_%) / |entry - stop_loss|`

None of this guarantees profitable trades. It guarantees losses are capped
and wins are structurally larger when the setup works.

## Local setup (VSCode)

```bash
cd btc_signal_bot
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# edit .env: add your Telegram bot token + chat id
python main.py
```

### Getting your Telegram bot token & chat ID
1. Message **@BotFather** on Telegram → `/newbot` → copy the token.
2. Message your new bot once (anything).
3. Visit `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates` → find your `chat.id`.

## Deploying to Hostinger VPS

```bash
# On the VPS
git clone <your-repo-url> btc_signal_bot   # or scp the folder over
cd btc_signal_bot
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
nano .env   # fill in real values

# Edit deploy/btc-signal-bot.service: replace your_vps_username and paths
sudo cp deploy/btc-signal-bot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable btc-signal-bot
sudo systemctl start btc-signal-bot

# Check status / logs
sudo systemctl status btc-signal-bot
tail -f /var/log/btc_signal_bot.log
```

## Config knobs (`.env`)

| Variable | Purpose |
|---|---|
| `SYMBOL` | Trading pair, e.g. `BTC/USDT` |
| `TREND_TIMEFRAME` / `ENTRY_TIMEFRAME` | Multi-timeframe analysis windows |
| `RISK_PER_TRADE_PCT` | % of equity risked per trade (advisory, for sizing formula) |
| `MIN_RR_RATIO` | Minimum reward:risk enforced on every signal |
| `MAX_SUGGESTED_LEVERAGE` | Hard cap on suggested leverage in alerts |
| `ATR_STOP_MULTIPLIER` | How many ATRs away the stop-loss sits |
| `CHECK_INTERVAL_SECONDS` | How often the bot checks for a new signal |

## Not included yet (future additions)
- Backtesting harness (recommend before running live — see earlier discussion on walk-forward testing)
- Auto-execution (this bot is alert-only by design)
- Liquidation cluster data (Coinglass API) as an added confirmation layer
