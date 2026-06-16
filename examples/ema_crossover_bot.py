"""Simple EMA crossover trading bot example using ccxt.

Configure the bot with environment variables before running it:

    EXCHANGE_ID=binance \
    API_KEY=... \
    API_SECRET=... \
    SYMBOL=BTC/USDT \
    TRADE_AMOUNT=0.001 \
    python examples/ema_crossover_bot.py

This example is educational only and is not financial advice. Test with a
sandbox/paper-trading account before placing real orders.
"""

from __future__ import annotations

import os
import time

import ccxt
import pandas as pd
import ta

EXCHANGE_ID = os.getenv("EXCHANGE_ID", "binance")
API_KEY = os.getenv("API_KEY")
API_SECRET = os.getenv("API_SECRET")
SYMBOL = os.getenv("SYMBOL", "BTC/USDT")
TIMEFRAME = os.getenv("TIMEFRAME", "1m")
TRADE_AMOUNT = float(os.getenv("TRADE_AMOUNT", "0.001"))
POLL_SECONDS = int(os.getenv("POLL_SECONDS", "60"))
ERROR_SLEEP_SECONDS = int(os.getenv("ERROR_SLEEP_SECONDS", "30"))
OHLCV_LIMIT = int(os.getenv("OHLCV_LIMIT", "100"))


def build_exchange() -> ccxt.Exchange:
    """Create a ccxt exchange client from environment configuration."""
    exchange_class = getattr(ccxt, EXCHANGE_ID)
    return exchange_class(
        {
            "apiKey": API_KEY,
            "secret": API_SECRET,
            "enableRateLimit": True,
        }
    )


exchange = build_exchange()


def fetch_data() -> pd.DataFrame:
    """Fetch OHLCV candles and return them as a DataFrame."""
    candles = exchange.fetch_ohlcv(SYMBOL, timeframe=TIMEFRAME, limit=OHLCV_LIMIT)
    df = pd.DataFrame(
        candles,
        columns=["timestamp", "open", "high", "low", "close", "volume"],
    )
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    return df


def generate_signal(df: pd.DataFrame) -> str | None:
    """Return BUY/SELL when the 9 EMA crosses the 20 EMA, otherwise None."""
    if len(df) < 20:
        return None

    df = df.copy()
    df["ema9"] = ta.trend.ema_indicator(df["close"], window=9)
    df["ema20"] = ta.trend.ema_indicator(df["close"], window=20)

    last = df.iloc[-1]
    previous = df.iloc[-2]

    if previous["ema9"] < previous["ema20"] and last["ema9"] > last["ema20"]:
        return "BUY"

    if previous["ema9"] > previous["ema20"] and last["ema9"] < last["ema20"]:
        return "SELL"

    return None


def place_order(signal: str) -> None:
    """Place a market order for the generated trading signal."""
    try:
        if signal == "BUY":
            order = exchange.create_market_buy_order(SYMBOL, TRADE_AMOUNT)
            print("BUY ORDER EXECUTED")
            print(order)
        elif signal == "SELL":
            order = exchange.create_market_sell_order(SYMBOL, TRADE_AMOUNT)
            print("SELL ORDER EXECUTED")
            print(order)
    except Exception as exc:  # noqa: BLE001 - keep bot loop alive and log exchange errors.
        print("Order Error:", exc)


def run_bot() -> None:
    """Run the bot loop until the process is interrupted."""
    print("Bot Started...")
    last_signal: str | None = None

    while True:
        try:
            df = fetch_data()
            signal = generate_signal(df)

            if signal and signal != last_signal:
                print(f"New Signal: {signal}")
                place_order(signal)
                last_signal = signal
            else:
                print("No new signal")

            time.sleep(POLL_SECONDS)
        except KeyboardInterrupt:
            print("Bot stopped by user")
            raise
        except Exception as exc:  # noqa: BLE001 - keep retrying after transient data errors.
            print("Bot Error:", exc)
            time.sleep(ERROR_SLEEP_SECONDS)


if __name__ == "__main__":
    run_bot()
