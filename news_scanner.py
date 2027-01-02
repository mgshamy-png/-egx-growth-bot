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
def scan_egx_playwright(url):
    results = []
    seen = set()
    now = datetime.now(ZoneInfo("Africa/Cairo"))

    arabic_months = {
        1: "يناير",
        2: "فبراير",
        3: "مارس",
        4: "أبريل",
        5: "مايو",
        6: "يونيو",
        7: "يوليو",
        8: "أغسطس",
        9: "سبتمبر",
        10: "أكتوبر",
        11: "نوفمبر",
        12: "ديسمبر"
    }

    target_date = f"{now.day} {arabic_months[now.month]} {now.year}"
    report_date = now.strftime("%Y-%m-%d")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()

        try:
            connected = False

            for attempt in range(1, 4):
                try:
                    print(f"EGX connection attempt {attempt}/3")

                    page.goto(
                        url,
                        wait_until="domcontentloaded",
                        timeout=60000
                    )

                    page.wait_for_timeout(8000)
                    connected = True
                    print("EGX CONNECTED SUCCESSFULLY")
                    break

                except Exception as e:
                    print(f"EGX attempt {attempt} failed: {e}")
                    time.sleep(5)

            if not connected:
                raise Exception("EGX connection failed after 3 attempts")

            page_number = 1

            while True:
                buttons = page.get_by_text(
                    "عرض التفاصيل",
                    exact=True
                )

                total = buttons.count()
                print(
                    f"EGX PAGE {page_number}: "
                    f"{total} news items"
                )

                for i in range(total):
                    buttons = page.get_by_text(
                        "عرض التفاصيل",
                        exact=True
                    )

                    buttons.nth(i).click()
                    page.wait_for_timeout(500)

                    dialog = page.locator('[role="dialog"]')

                    if dialog.count() == 0:
                        continue

                    details = dialog.inner_text()
                    lines = [
                        line.strip()
                        for line in details.splitlines()
                        if line.strip()
                    ]

                    if target_date not in details:
                        page.keyboard.press("Escape")
                        page.wait_for_timeout(200)
                        continue

                    title = ""
                    for line in lines:
                        if line != "تفاصيل الخبر":
                            title = line
                            break

                    if not title:
                        page.keyboard.press("Escape")
                        continue

                    code = ""
                    company = ""
                    attachment = ""
                    announcement = ""

                    for i_line, line in enumerate(lines):
                        if line == "الكود" and i_line + 1 < len(lines):
                            code = lines[i_line + 1]

                        if line.startswith("اسم الشركة"):
                            company = line.split(":", 1)[-1].strip()

                        if line.startswith("مضمون الإعلان") or line.startswith("مضمون الاعلان"):
                            announcement = " ".join(lines[i_line + 1:])

                    pdf_links = dialog.locator("a[href]")
                    for j in range(pdf_links.count()):
                        href = pdf_links.nth(j).get_attribute("href")
                        if href and ".pdf" in href.lower():
                            attachment = urljoin(url, href)
                            break

                    unique_key = (title, code, target_date)

                    if unique_key not in seen:
                        seen.add(unique_key)

                        results.append({
                            "source": "EGX",
                            "title": title,
                            "url": attachment or url,
                            "category": classify_news(
                                title + " " + announcement
                            ),
                            "date": report_date,
                            "code": code,
                            "company": company,
                            "details": announcement,
                            "attachment": attachment
                        })

                    page.keyboard.press("Escape")
                    page.wait_for_timeout(200)

                next_button = page.get_by_role(
                    "button",
                    name="التالي"
                )

                if next_button.count() == 0:
                    break

                if next_button.is_disabled():
                    break

                next_button.click()
                page.wait_for_timeout(1000)
                page_number += 1

            print("EGX TOTAL FOUND:", len(results))

        finally:
            browser.close()

    return results


def scan_source(source_name, url):
    if source_name == "EGX":
        return scan_egx_playwright(url)

    # FRA: keep the original requests/BeautifulSoup method
    html = fetch_page(url)

    if not html:
        print(f"WARNING: Could not fetch {source_name}")
        return None

    soup = BeautifulSoup(html, "html.parser")
    results = []

    today = datetime.now(ZoneInfo("Africa/Cairo")).date()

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

        if publish_date is None or publish_date != today:
            continue

        results.append({
            "source": source_name,
            "title": title,
            "url": article_url,
            "category": classify_news(title),
            "date": publish_date.strftime("%Y-%m-%d")
        })

    return results


def scan_news():
    all_news = []
    failed_sources = []

    for source_name, url in SOURCES.items():
        print(f"Scanning {source_name}...")

        try:
            news = scan_source(source_name, url)

            if news is None:
                failed_sources.append(source_name)
                continue

            all_news.extend(news)
            print(f"Found {len(news)} items")

        except Exception as e:
            print(f"ERROR scanning {source_name}: {e}")
            failed_sources.append(source_name)

    return all_news, failed_sources


def print_report(news, failed_sources=None):
    now = datetime.now(ZoneInfo("Africa/Cairo"))

    print("\n" + "=" * 55)
    print("EGX SMART TRADER - DAILY NEWS REPORT")
    print(now.strftime("%Y-%m-%d %H:%M"))
    print("=" * 55)

    if failed_sources:
        print("\nFailed sources:")
        for source in failed_sources:
            print("-", source)

    if not news:
        print("\nNo news found.")
        return

    priority = {
        "POTENTIALLY POSITIVE": 0,
        "MIXED": 1,
        "POTENTIALLY NEGATIVE": 2,
        "NEEDS REVIEW": 3
    }

    news.sort(
        key=lambda item: priority.get(item["category"], 4)
    )

    for item in news:
        print("\n--------------------------------")
        print("Source:", item["source"])
        print("Title:", item["title"])
        print("Company:", item.get("company", ""))
        print("Code:", item.get("code", ""))
        print("Publication Date:", item["date"])
        print("Classification:", item["category"])
        print("Details:", item.get("details", ""))
        print("Attachment:", item.get("attachment", ""))
        print("Link:", item["url"])

    print("\nEnd of report.")
    print("Classification is preliminary.")
    print("Always verify the original disclosure.")


if __name__ == "__main__":
    news, failed_sources = scan_news()
    print_report(news, failed_sources)