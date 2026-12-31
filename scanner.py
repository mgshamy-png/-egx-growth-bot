import pandas as pd

from data_fetcher import fetch_all_stocks
from analysis import analyze_stock


def scan_market():

    print("Starting EGX Smart Trader...")
    print("Downloading stock data...")

    stock_data = fetch_all_stocks()

    results = []

    for symbol, data in stock_data.items():

        try:
            print(f"Analyzing {symbol}...")

            analysis = analyze_stock(data)

            liquidity = (
                data["Close"].tail(20)
                * data["Volume"].tail(20)
            ).mean()

            results.append({
                "Symbol": symbol,
                "Score": analysis["score"],
                "Decision": analysis["decision"],
                "Signals": ", ".join(analysis["signals"]),
                "Liquidity": round(liquidity, 2),
                "Close": round(float(data["Close"].iloc[-1]), 2)
            })

        except Exception as error:
            print(f"Analysis error {symbol}: {error}")

    if not results:
        print("No stocks analyzed.")
        return None

    df = pd.DataFrame(results)

    df = df.sort_values(
        by=["Score", "Liquidity"],
        ascending=[False, False]
    )

    print("\n========== TOP 3 STOCKS ==========")

    print(df.head(3).to_string(index=False))

    return df


if __name__ == "__main__":
    scan_market()
