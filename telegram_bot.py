import os
import urllib.parse
import urllib.request
import json

from scanner import scan_market


def send_telegram_message(message):
    token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        print("Telegram secrets are missing!")
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    payload = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": message
    }).encode()

    request = urllib.request.Request(url, data=payload)

    with urllib.request.urlopen(request) as response:
        result = json.loads(response.read().decode())

    print("Telegram message sent:", result.get("ok"))


def run_bot():
    df = scan_market()

    if df is None or df.empty:
        send_telegram_message("لم يتم العثور على أسهم للتحليل اليوم.")
        return

    top3 = df.head(3)

    message = "📊 EGX Smart Trader\n"
    message += "أفضل 3 فرص اليوم:\n\n"

    for _, stock in top3.iterrows():
        message += f"📌 {stock['Symbol']}\n"
        message += f"Score: {stock['Score']}/100\n"
        message += f"Decision: {stock['Decision']}\n"
        message += f"Price: {stock['Close']}\n"
        message += f"Volume This Hour: {stock['Volume']:,.0f}\n"
        message += f"Previous Hour Volume: {stock['Previous Hour Volume']:,.0f}\n"
        message += f"Volume Change: {stock['Volume Change %']}%\n"
        message += f"Volume Status: {'INCREASED' if stock['Volume Increased'] else 'DECREASED'}\n"
        message += f"Signals: {stock['Signals']}\n\n"

    send_telegram_message(message)


if __name__ == "__main__":
    run_bot()
