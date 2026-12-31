from numpy.strings import title
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from datetime import datetime
from zoneinfo import ZoneInfo

# EGX Smart Trader - News Scanner

SOURCES = {
    "EGX": "https://beta.egx.com.eg/ar/media-center?tab=disclosures",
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
        "User-Agent": "Mozilla/5.0"
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=20
        )
        response.raise_for_status()
        response.encoding = response.apparent_encoding
        return response.text

    except requests.RequestException as e:
        print(f"Source error: {url} - {e}")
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
    html = fetch_page(article_url)


    if not html:
        return None

    soup = BeautifulSoup(html, "html.parser")

    meta_tags = [
        {"property": "article:published_time"},
        {"name": "datePublished"},
        {"itemprop": "datePublished"},
        {"name": "pubdate"},
        {"name": "publishdate"},
    ]

    for attrs in meta_tags:
        tag = soup.find("meta", attrs=attrs)

        if tag and tag.get("content"):
            try:
                date_value = tag["content"].strip()
                published = datetime.fromisoformat(
                    date_value.replace("Z", "+00:00")
                )

                if published.tzinfo:
                    published = published.astimezone(
                        ZoneInfo("Africa/Cairo")
                    )

                return published.date()

            except ValueError:
                continue

    for tag in soup.find_all("time"):
        date_value = tag.get("datetime")

        if date_value:
            try:
                published = datetime.fromisoformat(
                    date_value.replace("Z", "+00:00")
                )

                if published.tzinfo:
                    published = published.astimezone(
                        ZoneInfo("Africa/Cairo")
                    )

                return published.date()

            except ValueError:
                continue

    return None
def scan_source(source_name, url):
    html = fetch_page(url)

    if not html:
        print(f"WARNING: Could not fetch {source_name}")
        return None

    soup = BeautifulSoup(html, "html.parser")
    results = []

    today = datetime.now(
        ZoneInfo("Africa/Cairo")
    ).date()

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


if __name__ == "__main__":
    news, failed_sources = scan_news()
    print_report(news, failed_sources)