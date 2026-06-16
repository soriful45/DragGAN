"""MetaTrader 5 EMA crossover trading bot example.

This script places BUY/SELL market orders when EMA(9) crosses EMA(20).
It is educational only and is not financial advice. Run it on a demo account
first.

Quick start:
    pip install MetaTrader5 pandas ta
    # Open the MetaTrader 5 terminal and log in to your demo account.
    MT5_SYMBOL=EURUSD MT5_LOT=0.01 python examples/mt5_ema_crossover_bot.py

Optional login from environment variables:
    MT5_LOGIN=123456 MT5_PASSWORD=secret MT5_SERVER="Broker-Demo" \
    MT5_SYMBOL=EURUSD MT5_LOT=0.01 python examples/mt5_ema_crossover_bot.py
"""

from __future__ import annotations

import os
import time
from dataclasses import dataclass

import MetaTrader5 as mt5
import pandas as pd
import ta


@dataclass(frozen=True)
class BotConfig:
    symbol: str = os.getenv("MT5_SYMBOL", "EURUSD")
    lot: float = float(os.getenv("MT5_LOT", "0.01"))
    timeframe_name: str = os.getenv("MT5_TIMEFRAME", "M1")
    candles: int = int(os.getenv("MT5_CANDLES", "100"))
    poll_seconds: int = int(os.getenv("MT5_POLL_SECONDS", "60"))
    deviation: int = int(os.getenv("MT5_DEVIATION", "20"))
    magic: int = int(os.getenv("MT5_MAGIC", "900920"))


TIMEFRAMES = {
    "M1": mt5.TIMEFRAME_M1,
    "M5": mt5.TIMEFRAME_M5,
    "M15": mt5.TIMEFRAME_M15,
    "M30": mt5.TIMEFRAME_M30,
    "H1": mt5.TIMEFRAME_H1,
    "H4": mt5.TIMEFRAME_H4,
    "D1": mt5.TIMEFRAME_D1,
}

CONFIG = BotConfig()


def initialize_mt5() -> None:
    """Connect to an already-open MT5 terminal or log in with env vars."""
    if not mt5.initialize():
        raise RuntimeError(f"MT5 initialize failed: {mt5.last_error()}")

    login = os.getenv("MT5_LOGIN")
    password = os.getenv("MT5_PASSWORD")
    server = os.getenv("MT5_SERVER")
    if login and password and server:
        if not mt5.login(int(login), password=password, server=server):
            raise RuntimeError(f"MT5 login failed: {mt5.last_error()}")

    if not mt5.symbol_select(CONFIG.symbol, True):
        raise RuntimeError(f"Could not select symbol {CONFIG.symbol}: {mt5.last_error()}")


def fetch_data() -> pd.DataFrame:
    """Fetch recent candles from MT5 and return them as a DataFrame."""
    timeframe = TIMEFRAMES.get(CONFIG.timeframe_name.upper())
    if timeframe is None:
        valid = ", ".join(sorted(TIMEFRAMES))
        raise ValueError(f"Unsupported MT5_TIMEFRAME={CONFIG.timeframe_name!r}; use one of: {valid}")

    rates = mt5.copy_rates_from_pos(CONFIG.symbol, timeframe, 0, CONFIG.candles)
    if rates is None or len(rates) == 0:
        raise RuntimeError(f"No rates returned for {CONFIG.symbol}: {mt5.last_error()}")

    df = pd.DataFrame(rates)
    df["time"] = pd.to_datetime(df["time"], unit="s", utc=True)
    return df


def generate_signal(df: pd.DataFrame) -> str | None:
    """Return BUY/SELL when EMA(9) crosses EMA(20), otherwise None."""
    if len(df) < 20:
        return None

    df = df.copy()
    df["ema9"] = ta.trend.ema_indicator(df["close"], window=9)
    df["ema20"] = ta.trend.ema_indicator(df["close"], window=20)

    previous = df.iloc[-2]
    last = df.iloc[-1]

    if previous["ema9"] < previous["ema20"] and last["ema9"] > last["ema20"]:
        return "BUY"
    if previous["ema9"] > previous["ema20"] and last["ema9"] < last["ema20"]:
        return "SELL"
    return None


def place_order(signal: str) -> None:
    """Place a BUY or SELL market order through MetaTrader 5."""
    tick = mt5.symbol_info_tick(CONFIG.symbol)
    if tick is None:
        raise RuntimeError(f"Could not get tick for {CONFIG.symbol}: {mt5.last_error()}")

    order_type = mt5.ORDER_TYPE_BUY if signal == "BUY" else mt5.ORDER_TYPE_SELL
    price = tick.ask if signal == "BUY" else tick.bid
    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": CONFIG.symbol,
        "volume": CONFIG.lot,
        "type": order_type,
        "price": price,
        "deviation": CONFIG.deviation,
        "magic": CONFIG.magic,
        "comment": "EMA crossover bot",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC,
    }

    result = mt5.order_send(request)
    if result is None:
        raise RuntimeError(f"order_send returned None: {mt5.last_error()}")
    if result.retcode != mt5.TRADE_RETCODE_DONE:
        raise RuntimeError(f"Order failed: retcode={result.retcode}, result={result}")

    print(f"{signal} ORDER EXECUTED")
    print(result)


def run_bot() -> None:
    """Start the polling loop and trade each new crossover once."""
    initialize_mt5()
    print(f"Bot started for {CONFIG.symbol} on {CONFIG.timeframe_name}")
    last_signal: str | None = None

    try:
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

                time.sleep(CONFIG.poll_seconds)
            except KeyboardInterrupt:
                print("Bot stopped by user")
                raise
            except Exception as exc:  # noqa: BLE001 - keep retrying after transient MT5 errors.
                print("Bot Error:", exc)
                time.sleep(30)
    finally:
        mt5.shutdown()


if __name__ == "__main__":
    run_bot()
