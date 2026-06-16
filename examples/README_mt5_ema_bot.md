# Running the MetaTrader 5 EMA Crossover Bot

This example is for **MetaTrader 5 (MT5)**, not `ccxt`. Use a demo account first.

## 1. Install dependencies

```bash
pip install MetaTrader5 pandas ta
```

The official `MetaTrader5` Python package works with a locally installed MT5 terminal.

## 2. Open MT5

1. Install and open the MetaTrader 5 desktop terminal.
2. Log in to your broker demo account.
3. Make sure **Algo Trading** is enabled.
4. Confirm the symbol you want to trade is visible in Market Watch, for example `EURUSD`.

## 3. Run with the already-open terminal

From the repository root:

```bash
MT5_SYMBOL=EURUSD MT5_LOT=0.01 python examples/mt5_ema_crossover_bot.py
```

## 4. Optional environment variables

```bash
MT5_LOGIN=123456 \
MT5_PASSWORD='your-password' \
MT5_SERVER='YourBroker-Demo' \
MT5_SYMBOL=EURUSD \
MT5_LOT=0.01 \
MT5_TIMEFRAME=M1 \
python examples/mt5_ema_crossover_bot.py
```

Supported `MT5_TIMEFRAME` values are `M1`, `M5`, `M15`, `M30`, `H1`, `H4`, and `D1`.

## 5. Stop the bot

Press `Ctrl+C`. The script shuts down the MT5 connection before exiting.
