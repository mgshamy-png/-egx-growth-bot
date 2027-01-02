import os
import urllib.parse
import urllib.request
import json
from datetime import datetime
from zoneinfo import ZoneInfo

from scanner import scan_market
from news_scanner import scan_news


def send_telegram_message(message):
    token = os.getenv("TELEGRAM_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")

    if not token or not chat_id:
        print("Telegram secrets are missing!")
        return

    url = f"https://api.telegram.org/bot{token}/sendMessage"

    # تقسيم الرسالة لتجنب حد تيليجرام البالغ 4096 حرفًا
    lines = message.split("\n")
    chunks = []
    current_chunk = ""

    for line in lines:
        if len(current_chunk) + len(line) + 1 > 3800:
            if current_chunk:
                chunks.append(current_chunk)
            current_chunk = line
        else:
            current_chunk += ("\n" if current_chunk else "") + line

    if current_chunk:
        chunks.append(current_chunk)

    for chunk in chunks:
        payload = urllib.parse.urlencode({
            "chat_id": chat_id,
            "text": chunk
        }).encode()

        request = urllib.request.Request(url, data=payload)

        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode())

        print("Telegram message sent:", result.get("ok"))


def format_market_report():
    message = "📊 EGX SMART TRADER\n"
    message += "أفضل 3 فرص في السوق:\n\n"

    try:
        df = scan_market()

        if df is None or df.empty:
            message += "لم يتم العثور على أسهم للتحليل اليوم.\n"
            return message

        top3 = df.head(3)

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

    except Exception as e:
        message += f"حدث خطأ أثناء تحليل الأسهم: {e}\n"

    return message


def format_news_report():
    now = datetime.now(ZoneInfo("Africa/Cairo"))

    message = "\n\n"
    message += "📰 EGX SMART TRADER - DAILY NEWS REPORT\n"
    message += now.strftime("%Y-%m-%d %H:%M")
    message += "\n\n"

    try:
        news, failed_sources = scan_news()

        if failed_sources:
            message += "⚠️ مصادر تعذر الاتصال بها:\n"
            message += ", ".join(failed_sources) + "\n\n"

        if not news:
            message += "لا توجد أخبار جديدة منشورة اليوم.\n"
            return message

        for item in news:
            message += "------------------------------\n"
            message += f"المصدر: {item.get('source', '')}\n"
            message += f"العنوان: {item.get('title', '')}\n"

            if item.get("company"):
                message += f"الشركة: {item['company']}\n"

            if item.get("code"):
                message += f"الكود: {item['code']}\n"

            message += f"تاريخ النشر: {item.get('date', '')}\n"
            message += f"التصنيف: {item.get('category', '')}\n"

            if item.get("details"):
                message += f"التفاصيل: {item['details']}\n"

            if item.get("attachment"):
                message += f"PDF: {item['attachment']}\n"

            message += f"الرابط: {item.get('url', '')}\n\n"

    except Exception as e:
        message += f"حدث خطأ أثناء سحب الأخبار: {e}\n"

    message += "\nالتصنيف مبدئي، ويرجى مراجعة الإفصاح الأصلي."

    return message


def run_bot():
    now = datetime.now(ZoneInfo("Africa/Cairo"))

    message = "🤖 EGX SMART TRADER DAILY REPORT\n"
    message += now.strftime("%Y-%m-%d %H:%M")
    message += "\n\n"

    message += format_market_report()
    message += format_news_report()

    send_telegram_message(message)


if __name__ == "__main__":
    run_bot()
