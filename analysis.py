import pandas as pd
import numpy as np


def analyze_stock(data):

    data = data.copy()

    # RSI
    delta = data["Close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(alpha=1/14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/14, adjust=False).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    data["RSI"] = 100 - (100 / (1 + rs))

    # Stochastic
    low14 = data["Low"].rolling(14).min()
    high14 = data["High"].rolling(14).max()

    data["Stoch"] = (
        (data["Close"] - low14) /
        (high14 - low14).replace(0, np.nan)
    ) * 100

    data["Stoch_Signal"] = data["Stoch"].rolling(3).mean()

    # MACD
    ema12 = data["Close"].ewm(span=12, adjust=False).mean()
    ema26 = data["Close"].ewm(span=26, adjust=False).mean()

    data["MACD"] = ema12 - ema26
    data["MACD_Signal"] = data["MACD"].ewm(
        span=9, adjust=False
    ).mean()

    # ADX
    high = data["High"]
    low = data["Low"]
    close = data["Close"]

    plus_dm = high.diff()
    minus_dm = -low.diff()

    plus_dm = plus_dm.where(
        (plus_dm > minus_dm) & (plus_dm > 0), 0
    )
    minus_dm = minus_dm.where(
        (minus_dm > plus_dm) & (minus_dm > 0), 0
    )

    tr = pd.concat([
        high - low,
        (high - close.shift()).abs(),
        (low - close.shift()).abs()
    ], axis=1).max(axis=1)

    atr = tr.ewm(alpha=1/14, adjust=False).mean()

    plus_di = 100 * plus_dm.ewm(
        alpha=1/14, adjust=False
    ).mean() / atr

    minus_di = 100 * minus_dm.ewm(
        alpha=1/14, adjust=False
    ).mean() / atr

    dx = 100 * (plus_di - minus_di).abs() / (
        plus_di + minus_di
    ).replace(0, np.nan)

    data["ADX"] = dx.ewm(
        alpha=1/14, adjust=False
    ).mean()

    # Latest values
    last = data.iloc[-1]
    previous = data.iloc[-2]

    score = 0
    signals = []

    # RSI Turning Up
    rsi_turning_up = last["RSI"] > previous["RSI"]

    if rsi_turning_up:
        score += 20
        signals.append("RSI Turning Up")

    # RSI Oversold
    if last["RSI"] < 30:
        score += 20
        signals.append("RSI Oversold")

    # Stochastic Bullish Cross
    bullish_cross = (
        previous["Stoch"] <= previous["Stoch_Signal"]
        and last["Stoch"] > last["Stoch_Signal"]
    )

    if bullish_cross:
        score += 20
        signals.append("Stochastic Bullish Cross")

    # Stochastic 50 Reversal
    stoch_50_reversal = (
        previous["Stoch"] <= previous["Stoch_Signal"]
        and last["Stoch"] > last["Stoch_Signal"]
        and 45 <= last["Stoch"] <= 55
        and previous["Stoch"] < 50
        and last["Stoch"] > previous["Stoch"]
    )

    if stoch_50_reversal:
        score += 30
        signals.append("Stochastic 50 Reversal")

    # MACD Positive
    if last["MACD"] > last["MACD_Signal"]:
        score += 25
        signals.append("MACD Positive")

    # Strong Trend
    if last["ADX"] > 20 and plus_di.iloc[-1] > minus_di.iloc[-1]:
        score += 15
        signals.append("Strong Trend")

    final_score = round((score / 130) * 100)
    final_score = min(final_score, 100)

    decision = "BUY WATCH" if final_score >= 60 else "WAIT"

    return {
        "score": final_score,
        "signals": signals,
        "decision": decision
    }
