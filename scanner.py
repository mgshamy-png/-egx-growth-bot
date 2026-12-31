import pandas as pd

from data_fetcher import fetch_all_stocks
from analysis import analyze_stock


def scan_market():

    print("\nEGX SMART TRADER")
    print("============================")
    print("Scanning EGX stocks...")

    market_data = fetch_all_stocks()

    results = []

    for symbol, data in market_data.items():

        try:
            result = analyze_stock(data)

            liquidity = (
                data["Close"].tail(20)
                * data["Volume"].tail(20)
            ).mean()

            results.append({
                "Symbol": symbol,
                "Score": result["score"],
                "Signals": ", ".join(result["signals"]),
                "Decision": result["decision"],
                "Volume": data["Volume"].iloc[-1],
                "Avg Volume": data["Volume"].tail(20).mean(),
                "Liquidity": round(float(liquidity), 2),
                "Close": round(float(data["Close"].iloc[-1]), 2)
            })

            print(f"Analyzed: {symbol}")

        except Exception as e:
            print(f"Analysis Error {symbol}: {e}")

    if not results:
        print("No stocks analyzed successfully.")
        return None

    df = pd.DataFrame(results)

    df = df.sort_values(
        by=["Score", "Liquidity"],
        ascending=[False, False]
    )

    print("\nTOP 3 EGX OPPORTUNITIES")
    print("============================")
    print(df.head(3).to_string(index=False))

    return df


if __name__ == "__main__":
    scan_market()
