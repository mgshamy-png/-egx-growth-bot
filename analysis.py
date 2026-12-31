import pandas as pd
import ta
from divergence import detect_bullish_divergence


def analyze_stock(data):
    data["RSI"] = ta.momentum.RSIIndicator(
        data["Close"], window=14
    ).rsi()

    macd = ta.trend.MACD(data["Close"])
    data["MACD"] = macd.macd()
    data["MACD_Signal"] = macd.macd_signal()

    stoch = ta.momentum.StochasticOscillator(
        data["High"], data["Low"], data["Close"]
    )

    data["Stoch"] = stoch.stoch()
    data["Stoch_Signal"] = stoch.stoch_signal()
    data["ADX"] = ta.trend.ADXIndicator(
        data["High"], data["Low"], data["Close"]
    ).adx()

    bullish_divergence = detect_bullish_divergence(data)
    print("RSI Positive Divergence:", bullish_divergence)

    last = data.iloc[-1]
    previous = data.iloc[-2]

    rsi_turn_up = (
        data["RSI"].iloc[-15:-1].min() < 30
        and last["RSI"] > previous["RSI"]
    )
    stoch_bullish_cross = (
        previous["Stoch"] <= previous["Stoch_Signal"]
        and last["Stoch"] > last["Stoch_Signal"]
    )
    print("Previous Stoch:", previous["Stoch"])
    print("Previous Signal:", previous["Stoch_Signal"])
    print("Current Stoch:", last["Stoch"])
    print("Current Signal:", last["Stoch_Signal"])
    print("Bullish Cross:", stoch_bullish_cross)

    previous2 = data.iloc[-3]

    stoch_50_reversal = (
    previous["Stoch"] <= previous["Stoch_Signal"]
    and last["Stoch"] > last["Stoch_Signal"]
    and 45 <= last["Stoch"] <= 55
    and previous["Stoch"] < 50
    and last["Stoch"] > previous["Stoch"]
)
    print("K before:", previous2["Stoch"])
    print("D before:", previous2["Stoch_Signal"])

    print("K previous:", previous["Stoch"])
    print("D previous:", previous["Stoch_Signal"])

    print("K current:", last["Stoch"])
    print("D current:", last["Stoch_Signal"])

    print("50 Reversal:", stoch_50_reversal)
    print("Previous RSI:", previous["RSI"])
    print("Current RSI:", last["RSI"])
    print("RSI Turning Up:", rsi_turn_up)
    print("Lowest RSI in last 14 sessions:", data["RSI"].iloc[-15:-1].min())
    score = 0
    signals = []
    if bullish_divergence:
        score += 25
        signals.append("RSI Positive Divergence")
    if rsi_turn_up:
        score += 20
        signals.append("RSI Turning Up")
    if stoch_bullish_cross:
        score += 20
        signals.append("Stochastic Bullish Cross")
    if stoch_50_reversal:
        score += 30
        signals.append("Stochastic 50 Reversal")
        print("Stoch 2 sessions ago:", previous2["Stoch"])

    print("Previous Stoch:", previous["Stoch"])
    print("Current Stoch:", last["Stoch"])
    print("Stochastic 50 Reversal:", stoch_50_reversal)

    if last["RSI"] < 30:
        score += 20
        signals.append("RSI Oversold")

    if last["MACD"] > last["MACD_Signal"]:
        score += 25
        signals.append("MACD Positive")

    if last["Stoch"] < 20:
        score += 20
        signals.append("Stochastic Oversold")

    if last["ADX"] > 25:
        score += 15
        signals.append("Strong Trend")

    max_score = 175

    final_score = round((score / max_score) * 100)

    print("Score:", final_score, "/ 100")
    print("Signals:", signals)

    if final_score >= 60:
        decision = "BUY WATCH"
    else:
        decision = "WAIT"

    print(decision)

    return {
        "score": final_score,
        "signals": signals,
        "decision": decision
    }