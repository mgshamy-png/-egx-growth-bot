import yfinance as yf
import pandas as pd
from stocks import VALID_STOCKS as STOCKS
import time


def fetch_stock_data(symbol):

    try:
        data = yf.download(
            symbol,
            period="1y",
            interval="1d",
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

        required = [
            "Date", "Open", "High",
            "Low", "Close", "Volume"
        ]

        data = data[required]

        data = data.dropna()

        if len(data) < 50:
            print(f"INSUFFICIENT DATA: {symbol}")
            return None

        return data

    except Exception as e:
        print(f"ERROR {symbol}: {e}")
        return None


def fetch_all_stocks():

    results = {}

    for symbol in STOCKS:

        print(f"Downloading {symbol}...")

        data = fetch_stock_data(symbol)

        if data is not None:
            results[symbol] = data
            print(f"SUCCESS: {symbol} - {len(data)} records")

        time.sleep(1)

    print("----------------------------")
    print("TOTAL STOCKS:", len(STOCKS))
    print("SUCCESSFUL:", len(results))
    print("FAILED:", len(STOCKS) - len(results))

    return results