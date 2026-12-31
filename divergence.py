import pandas as pd


def detect_bullish_divergence(data, lookback=30):

    if len(data) < lookback:
        return False

    close = data["Close"].reset_index(drop=True)
    rsi = data["RSI"].reset_index(drop=True)

    recent_close = close.tail(lookback).reset_index(drop=True)
    recent_rsi = rsi.tail(lookback).reset_index(drop=True)

    price_lows = []

    for i in range(2, lookback - 2):

        if (
            recent_close.iloc[i] < recent_close.iloc[i - 1]
            and recent_close.iloc[i] < recent_close.iloc[i + 1]
            and recent_close.iloc[i] < recent_close.iloc[i - 2]
            and recent_close.iloc[i] < recent_close.iloc[i + 2]
        ):
            price_lows.append(i)

    if len(price_lows) < 2:
        return False

    first = price_lows[-2]
    second = price_lows[-1]

    lower_price = recent_close.iloc[second] < recent_close.iloc[first]
    higher_rsi = recent_rsi.iloc[second] > recent_rsi.iloc[first]

    return bool(lower_price and higher_rsi)