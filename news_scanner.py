import time
from playwright.sync_api import sync_playwright
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from datetime import datetime
from zoneinfo import ZoneInfo

# EGX Smart Trader - News Scanner

SOURCES = {
    "EGX": "https://beta.egx.com.eg/ar/media-center",
    "FRA": "https://fra.gov.eg/en/news/",
}

POSITIVE_KEYWORDS = [
    "زيادة رأس المال", "اكتتاب", "حق اكتتاب",
    "استحواذ", "عقد جديد", "توزيعات",
    "أرباح", "نمو الأرباح", "موافقة",
    "توسع", "زيادة المبيعات", "ترسية"
]

NEGATIVE_KEYWORDS = [
    "خسائر", "إيقاف", "شطب", "غرامة",
    "دعوى قضائية", "تراجع الأرباح",
    "إلغاء", "تعثر", "تصفية",
    "انخفاض المبيعات"
]

MIXED_KEYWORDS = [
    "تخفيض رأس المال", "إعادة هيكلة",
    "تغيير مجلس الإدارة"
]


def fetch_page(url):
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"
        )
    }

    for attempt in range(1, 4):
        try:
            print(f"Connecting to {url} - Attempt {attempt}/3")

            response = requests.get(
                url,
                headers=headers,
                timeout=(15, 45)
            )

            response.raise_for_status()
            response.encoding = response.apparent_encoding

            print(f"SUCCESS: Connected to {url}")
            return response.text

        except requests.RequestException as e:
            print(f"Attempt {attempt} failed: {e}")

            if attempt < 3:
                time.sleep(3)

    print(f"Source error: Could not fetch {url}")
    return None

def classify_news(title):
    text = title.lower()

    positive_keywords = [
        "زيادة رأس المال", "زيادة الأرباح", "نمو الأرباح",
        "توزيعات", "توزيع نقدي", "عقد جديد",
        "مشروع جديد", "ترسية", "فوز بمناقصة",
        "استحواذ", "توسع", "زيادة المبيعات",
        "موافقة على زيادة رأس المال",
        "ارتفاع الإيرادات",
        "capital increase", "dividend", "profit growth",
        "new contract", "acquisition", "expansion",
        "approval", "awarded", "revenue growth",
        "preliminary approval", "licensing approval"
    ]

    negative_keywords = [
        "خسائر", "تراجع الأرباح", "انخفاض الإيرادات",
        "إلغاء", "إيقاف", "غرامة", "تعثر",
        "تصفية", "إفلاس", "انخفاض المبيعات",
        "تراجع الإيرادات", "إلغاء عقد",
        "loss", "decline", "decrease",
        "cancellation", "suspension", "fine",
        "bankruptcy", "default", "investigation"
    ]

    mixed_keywords = [
        "إعادة هيكلة", "تخفيض رأس المال",
        "تغيير مجلس الإدارة", "restructuring",
        "capital reduction", "management change"
    ]

    positive = sum(word in text for word in positive_keywords)
    negative = sum(word in text for word in negative_keywords)
    mixed = any(word in text for word in mixed_keywords)

    if mixed or (positive and negative):
        return "MIXED"

    if positive > 0:
        return "POTENTIALLY POSITIVE"

    if negative > 0:
        return "POTENTIALLY NEGATIVE"

    return "NEEDS REVIEW"
def get_publish_date(article_url):
    import json
    import re

    html = fetch_page(article_url)
    if not html:
        return None

    soup = BeautifulSoup(html, "html.parser")

    def parse_date(value):
        if not value:
            return None

        value = str(value).strip()

        try:
            published = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )

            if published.tzinfo:
                published = published.astimezone(
                    ZoneInfo("Africa/Cairo")
                )

            return published.date()

        except ValueError:
            pass

        formats = [
            "%Y-%m-%d",
            "%Y-%m-%d %H:%M:%S",
            "%d/%m/%Y",
            "%d-%m-%Y",
            "%Y/%m/%d",
            "%d.%m.%Y",
        ]

        for fmt in formats:
            try:
                return datetime.strptime(
                    value[:19], fmt
                ).date()
            except ValueError:
                continue

        return None

    # 1. Check common metadata
    meta_names = [
        "article:published_time",
        "datePublished",
        "date",
        "pubdate",
        "publishdate",
        "DC.date",
        "DC.date.issued",
    ]

    for name in meta_names:
        tag = (
            soup.find("meta", property=name)
            or soup.find("meta", attrs={"name": name})
            or soup.find("meta", itemprop=name)
        )

        if tag:
            result = parse_date(tag.get("content"))
            if result:
                return result

    # 2. Check JSON-LD structured data
    for script in soup.find_all(
        "script", type="application/ld+json"
    ):
        try:
            data = json.loads(script.string or script.get_text())
        except (ValueError, TypeError):
            continue

        def find_dates(obj):
            if isinstance(obj, dict):
                for key in [
                    "datePublished",
                    "dateCreated",
                    "uploadDate",
                ]:
                    result = parse_date(obj.get(key))
                    if result:
                        return result

                for value in obj.values():
                    result = find_dates(value)
                    if result:
                        return result

            elif isinstance(obj, list):
                for item in obj:
                    result = find_dates(item)
                    if result:
                        return result

            return None

        result = find_dates(data)
        if result:
            return result
def scan_source(source_name, url):
    html = fetch_page(url)

    if not html:
        print(f"WARNING: Could not fetch {source_name}")
        return None

    soup = BeautifulSoup(html, "html.parser")
    results = []

    today = datetime(2026, 12, 31).date()

    excluded_words = [
        "بوابة التشريعات",
        "بوابة تشريعات",
        "الخدمات الالكترونية",
        "الخدمات الإلكترونية",
        "المركز الاعلامى",
        "المركز الإعلامي",
        "أخبار الشركات الأعضاء",
        "CORBEH",
        "عن البورصة",
    ]

    seen_urls = set()

    for link in soup.find_all("a", href=True):

        title = " ".join(
            link.get_text(" ", strip=True).split()
        )

        if len(title) < 25:
            continue

        if any(word in title for word in excluded_words):
            continue

        article_url = urljoin(url, link["href"])

        if not article_url.startswith("https://"):
            continue

        if article_url.rstrip("/") == url.rstrip("/"):
            continue

        if article_url in seen_urls:
            continue

        seen_urls.add(article_url)

        publish_date = get_publish_date(article_url)
        print("DEBUG:", title, publish_date)

        if publish_date is None:
            continue

        if publish_date != today:
            continue

        category = classify_news(title)

        results.append({
            "source": source_name,
            "title": title,
            "url": article_url,
            "category": category,
            "date": publish_date.strftime("%Y-%m-%d")
        })

    return results
def scan_news():
    all_news = []
    failed_sources = []

    for source_name, url in SOURCES.items():

        print(f"Scanning {source_name}...")

        news = scan_source(source_name, url)

        if news is None:
            failed_sources.append(source_name)
            print(f"FAILED: {source_name}")
            continue

        all_news.extend(news)

        print(f"Found {len(news)} items")

    return all_news, failed_sources

def print_report(news, failed_sources=None):

    now = datetime.now(
        ZoneInfo("Africa/Cairo")
    )

    print("\n" + "=" * 55)
    print("EGX SMART TRADER - DAILY NEWS REPORT")
    print(now.strftime("%Y-%m-%d %H:%M"))
    print("=" * 55)

    if not news:
        print("No news published today.")

    if failed_sources:
        print("\nFailed sources:")
        for source_name in failed_sources:
            print(f"- {source_name}")

    if failed_sources:
        print("\nWARNING: Some sources could not be scanned:")
        for source in failed_sources:
            print("-", source)

    if not news:
        if failed_sources:
            print("\nScan incomplete. News availability cannot be confirmed.")
        else:
            print("\nNo news published today.")
        return

    priority = {
        "POTENTIALLY POSITIVE": 0,
        "MIXED": 1,
        "POTENTIALLY NEGATIVE": 2,
        "NEEDS REVIEW": 3
    }

    news.sort(
        key=lambda item: priority.get(
            item["category"], 4
        )
    )

    for item in news:

        print("\n--------------------------------")
        print("Source:", item["source"])
        print("Title:", item["title"])
        print("Publication Date:", item["date"])
        print("Classification:", item["category"])
        print("Link:", item["url"])

    if failed_sources:
        print("\nFailed sources:")
        for source_name in failed_sources:
            print(f"- {source_name}")

    print("\nEnd of report.")
    print("Classification is preliminary.")
    print("Always verify the original disclosure.")
def test_egx_browser():
    url = "https://beta.egx.com.eg/ar/media-center"

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(8000)

            print("\nPAGE TEXT:")
            print(page.locator("body").inner_text()[:12000])
            print("\nEGX PAGE TITLE:", page.title())
            print("FINAL URL:", page.url)

            links = page.locator("a").all()

            print("\nVISIBLE LINKS:")

            count = 0
            for link in links:
                title = link.inner_text().strip()
                href = link.get_attribute("href")

                if title and href:
                    print(title[:150], "=>", href)
                    count += 1

                if count >= 50:
                    break

            print("\nTOTAL LINKS DISPLAYED:", count)
            print("\nNEWS DETAILS BUTTONS:")

            buttons = page.get_by_text("عرض التفاصيل", exact=True)
            print("TOTAL DETAILS BUTTONS:", buttons.count())

            for i in range(min(buttons.count(), 10)):
                item = buttons.nth(i)

                print("\nITEM", i + 1)

                item.click()
                page.wait_for_timeout(1500)

                print("URL AFTER CLICK:", page.url)
                print("PAGE TEXT AFTER CLICK:")
                print(page.locator("body").inner_text()[-4000:])

                print("DIALOGS:", page.locator('[role="dialog"]').count())

                page.keyboard.press("Escape")
                page.wait_for_timeout(500)

                print("ITEM HTML:")
                print(item.locator("xpath=..").evaluate(
                    "(el) => el.outerHTML"
                )[:2000])

        finally:
            browser.close()

if __name__ == "__main__":
    news, failed_sources = scan_news()
    print_report(news, failed_sources)