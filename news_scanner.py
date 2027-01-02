import json
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from datetime import datetime
from zoneinfo import ZoneInfo

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

# EGX Smart Trader - Daily News Scanner
# Keeps only items with a publication date matching today's Cairo date.

CAIRO = ZoneInfo("Africa/Cairo")

SOURCES = {
    "EGX": "https://beta.egx.com.eg/ar/media-center?tab=disclosures",
    "FRA": "https://fra.gov.eg/en/news/",
}

POSITIVE_KEYWORDS = [
    "زيادة رأس المال", "اكتتاب", "حق اكتتاب", "استحواذ", "عقد جديد",
    "توزيعات", "أرباح", "نمو الأرباح", "موافقة", "توسع",
    "زيادة المبيعات", "ترسية", "capital increase", "dividend",
    "profit growth", "new contract", "acquisition", "expansion",
    "approval", "awarded", "revenue growth",
]
NEGATIVE_KEYWORDS = [
    "خسائر", "إيقاف", "شطب", "غرامة", "دعوى قضائية",
    "تراجع الأرباح", "إلغاء", "تعثر", "تصفية", "انخفاض المبيعات",
    "loss", "decline", "decrease", "cancellation", "suspension",
    "fine", "bankruptcy", "default", "investigation",
]
MIXED_KEYWORDS = [
    "تخفيض رأس المال", "إعادة هيكلة", "تغيير مجلس الإدارة",
    "restructuring", "capital reduction", "management change",
]

EXCLUDED_TITLE_PARTS = [
    "بوابة التشريعات", "بوابة تشريعات", "الخدمات الالكترونية",
    "الخدمات الإلكترونية", "المركز الاعلامى", "المركز الإعلامي",
    "أخبار الشركات الأعضاء", "CORBEH", "عن البورصة",
]
DATE_META_KEYS = (
    "article:published_time", "datePublished", "date", "pubdate",
    "publishdate", "DC.date", "DC.date.issued",
)
DATE_TEXT_RE = re.compile(
    r"(?<!\d)(20\d{2}[-/]\d{1,2}[-/]\d{1,2}|"
    r"\d{1,2}[-/.]\d{1,2}[-/.]20\d{2})(?!\d)"
)


def fetch_rendered_page(url):
    """
    EGX renders its news cards in the browser after the initial HTML response.
    Use Playwright for EGX only; FRA continues using the existing requests flow.
    """
    if sync_playwright is None:
        print("EGX ERROR: Playwright is not installed. Install it and Chromium in the workflow.")
        return None

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
            page = browser.new_page(locale="ar-EG", timezone_id="Africa/Cairo")
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            # Give the site's client-side news cards time to render.
            page.wait_for_timeout(7000)
            page.wait_for_function(
                """() => {
                    const t = document.body ? document.body.innerText : "";
                    return t.length > 500 && !t.includes("جاري تحميل الأخبار...");
                }""",
                timeout=30000,
            )
            html = page.content()
            browser.close()
            return html
    except Exception as exc:
        print(f"EGX browser error: {exc}")
        return None


def fetch_page(url):
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 Chrome/120 Safari/537.36"
        ),
        "Accept-Language": "ar,en-US;q=0.9,en;q=0.8",
    }
    try:
        response = requests.get(url, headers=headers, timeout=25)
        response.raise_for_status()
        response.encoding = response.apparent_encoding or response.encoding
        return response.text
    except requests.RequestException as exc:
        print(f"Source error: {url} - {exc}")
        return None


def parse_date(value):
    if not value:
        return None
    value = str(value).strip()
    # ISO timestamps, including UTC offsets.
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=CAIRO)
        return dt.astimezone(CAIRO).date()
    except ValueError:
        pass

    formats = (
        "%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y",
        "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d %H:%M:%S",
    )
    for fmt in formats:
        try:
            return datetime.strptime(value[:19], fmt).date()
        except ValueError:
            continue
    return None


def dates_from_json(data):
    found = []
    keys = ("datePublished", "dateCreated", "uploadDate")
    if isinstance(data, dict):
        for key in keys:
            parsed = parse_date(data.get(key))
            if parsed:
                found.append(parsed)
        for value in data.values():
            found.extend(dates_from_json(value))
    elif isinstance(data, list):
        for item in data:
            found.extend(dates_from_json(item))
    return found


def extract_date_from_soup(soup):
    # Prefer explicit publication metadata.
    for key in DATE_META_KEYS:
        tag = (
            soup.find("meta", property=key)
            or soup.find("meta", attrs={"name": key})
            or soup.find("meta", itemprop=key)
        )
        if tag:
            parsed = parse_date(tag.get("content"))
            if parsed:
                return parsed

    for tag in soup.find_all("time"):
        parsed = parse_date(tag.get("datetime"))
        if parsed:
            return parsed
        parsed = parse_date(tag.get_text(" ", strip=True))
        if parsed:
            return parsed

    # Structured data.
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or script.get_text())
        except (ValueError, TypeError):
            continue
        dates = dates_from_json(data)
        if dates:
            return dates[0]

    # Visible date text on article/list cards.
    for node in soup.select(
        ".entry-date, .post-date, .published, .date, "
        ".news-date, .elementor-post-date, [class*='date']"
    ):
        parsed = parse_date(node.get_text(" ", strip=True))
        if parsed:
            return parsed

    return None


def extract_article_text(soup):
    # Remove navigation, scripts, styles, and repeated page furniture.
    for node in soup.select(
        "script, style, noscript, nav, header, footer, aside, "
        ".navigation, .breadcrumb, .sidebar, .share, .related-posts"
    ):
        node.decompose()

    candidates = soup.select(
        "article, .entry-content, .post-content, .news-content, "
        ".article-content, .elementor-widget-theme-post-content, main"
    )
    best_text = ""
    for node in candidates:
        text = "\n".join(
            line.strip() for line in node.stripped_strings if line.strip()
        )
        if len(text) > len(best_text):
            best_text = text

    if not best_text:
        body = soup.body or soup
        best_text = "\n".join(
            line.strip() for line in body.stripped_strings if line.strip()
        )

    # Remove very short page furniture and collapse duplicate whitespace.
    lines = [line for line in best_text.splitlines() if len(line) > 2]
    return "\n".join(lines).strip()


def classify_news(text):
    text = (text or "").lower()
    positive = sum(word in text for word in POSITIVE_KEYWORDS)
    negative = sum(word in text for word in NEGATIVE_KEYWORDS)
    mixed = any(word in text for word in MIXED_KEYWORDS)

    if mixed or (positive and negative):
        return "MIXED"
    if positive:
        return "POTENTIALLY POSITIVE"
    if negative:
        return "POTENTIALLY NEGATIVE"
    return "NEEDS REVIEW"


def normalize_url(base_url, href):
    if not href:
        return None
    absolute = urljoin(base_url, href.strip())
    parsed = urlparse(absolute)
    if parsed.scheme not in ("http", "https"):
        return None
    if not parsed.netloc:
        return None
    # Ignore anchors and common non-article assets.
    if parsed.path.lower().endswith(
        (".jpg", ".jpeg", ".png", ".gif", ".pdf", ".zip", ".doc", ".docx")
    ):
        return None
    return absolute.split("#", 1)[0]


def get_card_date(link):
    # Dates are often printed beside the title in the listing card,
    # not on the article page. Inspect only the link's nearby card.
    for parent in list(link.parents)[:5]:
        text = parent.get_text(" ", strip=True)
        if len(text) > 1800:
            continue
        for time_tag in parent.find_all("time"):
            parsed = parse_date(time_tag.get("datetime"))
            if parsed:
                return parsed
            parsed = parse_date(time_tag.get_text(" ", strip=True))
            if parsed:
                return parsed
        match = DATE_TEXT_RE.search(text)
        if match:
            parsed = parse_date(match.group(0))
            if parsed:
                return parsed
    return None


def collect_candidates(source_name, source_url, soup):
    candidates = []
    seen = set()

    for link in soup.find_all("a", href=True):
        title = " ".join(link.get_text(" ", strip=True).split())
        if len(title) < 12:
            continue
        if any(word in title for word in EXCLUDED_TITLE_PARTS):
            continue

        article_url = normalize_url(source_url, link["href"])
        if not article_url:
            continue
        if article_url.rstrip("/") == source_url.rstrip("/"):
            continue
        if article_url in seen:
            continue
        if urlparse(article_url).netloc != urlparse(source_url).netloc:
            continue

        seen.add(article_url)
        candidates.append({
            "source": source_name,
            "title": title,
            "url": article_url,
            "card_date": get_card_date(link),
        })

    return candidates


def scan_source(source_name, source_url):
    # EGX requires browser rendering; FRA keeps its existing requests-based method.
    if source_name == "EGX":
        html = fetch_rendered_page(source_url)
    else:
        html = fetch_page(source_url)

    if not html:
        print(f"WARNING: Could not fetch {source_name}")
        return None

    listing_soup = BeautifulSoup(html, "html.parser")
    candidates = collect_candidates(source_name, source_url, listing_soup)
    today = datetime.now(CAIRO).date()
    results = []

    print(f"DEBUG: {source_name} candidate cards found: {len(candidates)}")

    for item in candidates:
        if source_name == "EGX":
            article_html = fetch_rendered_page(item["url"])
        else:
            article_html = fetch_page(item["url"])

        article_soup = (
            BeautifulSoup(article_html, "html.parser") if article_html else None
        )

        article_date = extract_date_from_soup(article_soup) if article_soup else None
        publish_date = item["card_date"] or article_date

        print(
            f"DEBUG: {source_name} | {item['title'][:90]} | "
            f"card_date={item['card_date']} | article_date={article_date}"
        )

        # Strict same-day filter. Unknown dates are excluded.
        if publish_date is None or publish_date != today:
            continue

        article_text = extract_article_text(article_soup) if article_soup else ""
        if not article_text:
            continue

        results.append({
            "source": source_name,
            "title": item["title"],
            "content": article_text,
            "category": classify_news(item["title"] + " " + article_text),
            "date": publish_date.strftime("%Y-%m-%d"),
            "url": item["url"],
        })

    return results


def scan_news():
    all_news = []
    failed_sources = []

    for source_name, source_url in SOURCES.items():
        print(f"Scanning {source_name}...")
        news = scan_source(source_name, source_url)
        if news is None:
            failed_sources.append(source_name)
            print(f"FAILED: {source_name}")
            continue

        all_news.extend(news)
        print(f"Found {len(news)} items from {source_name}")

    # Deduplicate by normalized title.
    unique = {}
    for item in all_news:
        key = re.sub(r"\W+", "", item["title"].lower())
        unique.setdefault(key, item)

    return list(unique.values()), failed_sources


def print_report(news, failed_sources=None):
    now = datetime.now(CAIRO)
    today = now.date()

    print("\n" + "=" * 65)
    print("EGX SMART TRADER - DAILY NEWS REPORT")
    print(f"Report time (Cairo): {now:%Y-%m-%d %H:%M}")
    print(f"Publication date filter: {today:%Y-%m-%d}")
    print("=" * 65)

    if failed_sources:
        print("\nWARNING: These sources could not be scanned:")
        for source in failed_sources:
            print(f"- {source}")

    if not news:
        print("\nNo confirmed news published today.")
        if failed_sources:
            print("Scan incomplete: failed sources mean availability is unconfirmed.")
        return

    priority = {
        "POTENTIALLY POSITIVE": 0,
        "MIXED": 1,
        "POTENTIALLY NEGATIVE": 2,
        "NEEDS REVIEW": 3,
    }
    news.sort(key=lambda item: priority.get(item["category"], 4))

    for index, item in enumerate(news, 1):
        print("\n" + "-" * 65)
        print(f"{index}. [{item['source']}] {item['title']}")
        print(f"Publication date: {item['date']}")
        print(f"Classification: {item['category']}")
        print("\nNews content:")
        print(item["content"])
        # URL retained in the data for traceability, but intentionally not printed.

    print("\n" + "=" * 65)
    print("End of report.")
    print("Classification is preliminary; verify important disclosures at source.")


if __name__ == "__main__":
    news, failed_sources = scan_news()
    print_report(news, failed_sources)
