import yfinance as yf
import pandas as pd
import time
from stocks import STOCKS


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
            return None

        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)

        data = data.reset_index()

        required = ["Date", "Open", "High", "Low", "Close", "Volume"]
        data = data[required].dropna()

        if len(data) < 50:
            return None

        return data

    except Exception as error:
        print(f"Error downloading {symbol}: {error}")
        return None


def fetch_all_stocks():
    results = {}

    for symbol in STOCKS:
        print(f"Downloading {symbol}...")
        data = fetch_stock_data(symbol)

        if data is not None:
            results[symbol] = data
            print(f"SUCCESS: {symbol}")
        else:
            print(f"NO DATA: {symbol}")

        time.sleep(1)

    print("Successful stocks:", len(results))
    return results
