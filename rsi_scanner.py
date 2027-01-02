
import pandas as pd
import ta
import yfinance as yf
import time

from stocks import VALID_STOCKS


def fetch_rsi_data(symbol):

    try:
        data = yf.download(
            symbol,
            period="60d",
            interval="1h",
            progress=False,
            auto_adjust=True,
            threads=False
        )

        if data.empty:
            print(f"NO DATA: {symbol}")
            return None

        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)

        data = data.reset_index()

        if "Datetime" in data.columns:
            data = data.rename(
                columns={"Datetime": "Date"}
            )

        required = [
            "Date", "Open", "High",
            "Low", "Close", "Volume"
        ]

        data = data[required]
        data = data.dropna()

        return data

    except Exception as e:
        print(f"ERROR {symbol}: {e}")
        return None



def calculate_rsi(data):

    if data is None or data.empty:
        return None

    from datetime import time as dt_time

    data = data.copy()

    data["Date"] = pd.to_datetime(data["Date"])

    # ضبط التوقيت على توقيت القاهرة
    if data["Date"].dt.tz is None:
        data["Date"] = data["Date"].dt.tz_localize(
            "Africa/Cairo"
        )
    else:
        data["Date"] = data["Date"].dt.tz_convert(
            "Africa/Cairo"
        )

    data = data.sort_values("Date")
    data = data.set_index("Date")

    # الاحتفاظ بساعات جلسة EGX من 10 صباحاً
    # حتى الساعة 2 ظهراً فقط
    data = data[
        (data.index.day_of_week < 5)
        & (data.index.time >= dt_time(10, 0))
        & (data.index.time < dt_time(14, 0))
    ]

    if data.empty:
        return None

    # تكوين شمعة واحدة مكتملة من أربع ساعات
    candles = data.resample(
        "4h",
        origin="start_day",
        offset="10h",
        closed="left",
        label="left"
    ).agg({
        "Open": "first",
        "High": "max",
        "Low": "min",
        "Close": "last",
        "Volume": "sum"
    })

    # لا نقبل شمعة ناقصة
    candle_counts = data["Close"].resample(
        "4h",
        origin="start_day",
        offset="10h",
        closed="left",
        label="left"
    ).count()

    candles = candles[candle_counts == 4]
    candles = candles.dropna()

    if len(candles) < 20:
        return None

    candles["RSI"] = ta.momentum.RSIIndicator(
        close=candles["Close"],
        window=14
    ).rsi()

    return candles


def scan_rsi_oversold():

    results = []

    print("\nEGX RSI 4H SCANNER")
    print("========================")

    for symbol in VALID_STOCKS:

        print(f"Scanning {symbol}...")

        try:
            raw_data = fetch_rsi_data(symbol)

            if raw_data is None:
                continue

            data = calculate_rsi(raw_data)

            if data is None:
                continue

            last = data.iloc[-1]

            rsi_value = last["RSI"]

            if pd.isna(rsi_value):
                continue

            if rsi_value < 30:

                results.append({
                    "Symbol": symbol,
                    "Price": round(
                        float(last["Close"]), 2
                    ),
                    "RSI": round(
                        float(rsi_value), 2
                    )
                })

                print(
                    f"FOUND: {symbol} | "
                    f"Price: {last['Close']:.2f} | "
                    f"RSI: {rsi_value:.2f}"
                )

        except Exception as e:
            print(f"ERROR {symbol}: {e}")

        time.sleep(1)

    if not results:

        print("No stocks with RSI below 30.")

        return pd.DataFrame(
            columns=["Symbol", "Price", "RSI"]
        )

    df = pd.DataFrame(results)

    df = df.sort_values(
        by="RSI",
        ascending=True
    ).reset_index(drop=True)

    print("\nRSI OVERSOLD STOCKS")
    print("========================")

    print(df.to_string(index=False))

    return df


if __name__ == "__main__":

    df = scan_rsi_oversold()

    print("\nFINAL RSI RESULTS")
    print("========================")

    if df.empty:
        print("No oversold stocks found.")
    else:
        print(df.to_string(index=False))