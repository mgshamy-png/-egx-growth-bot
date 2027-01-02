from datetime import datetime
from zoneinfo import ZoneInfo

from rsi_scanner import scan_rsi_oversold
from telegram_bot import send_telegram_message


def format_rsi_report():

    now = datetime.now(ZoneInfo("Africa/Cairo"))

    message = "📊 EGX SMART TRADER\n"
    message += "RSI OVERSOLD SCANNER - 4H\n"
    message += now.strftime("%Y-%m-%d %H:%M")
    message += "\n\n"

    try:
        df = scan_rsi_oversold()

        if df is None or df.empty:
            message += "لا توجد أسهم RSI أقل من 30 حالياً.\n"
            return message

        message += f"عدد الأسهم المكتشفة: {len(df)}\n\n"

        for _, stock in df.iterrows():

            message += "----------------------\n"
            message += f"السهم: {stock['Symbol']}\n"
            message += f"السعر: {stock['Price']:.2f}\n"
            message += f"RSI 14 (4H): {stock['RSI']:.2f}\n\n"

        message += "الترتيب من أقل RSI إلى أعلى RSI.\n"

    except Exception as e:
        message += f"حدث خطأ أثناء فحص RSI: {e}\n"

    return message


def run_rsi_bot():

    print("Starting EGX RSI Telegram Scanner...")

    message = format_rsi_report()

    send_telegram_message(message)

    print("RSI Telegram report completed.")


if __name__ == "__main__":
    run_rsi_bot()
