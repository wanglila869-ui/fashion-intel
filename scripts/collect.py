
import json
import re
import time
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from html import unescape

# FASHION INTEL — RSS Collector 1.0

FEEDS = [
    {
        "name": "WWD",
        "url": "https://wwd.com/feed/",
        "category": "INDUSTRY"
    },
    {
        "name": "FashionUnited",
        "url": "https://fashionunited.com/rss-news",
        "category": "INDUSTRY"
    },
    {
        "name": "Vogue",
        "url": "https://www.vogue.com/feed/rss",
        "category": "FASHION"
    }
]

MAX_ITEMS = 40

KEYWORDS = [
    "fashion", "runway", "collection", "designer",
    "brand", "couture", "trend", "style", "textile",
    "fabric", "fashion week", "apparel", "luxury",
    "model", "silhouette", "color", "colour",
    "campaign", "retail", "garment", "menswear",
    "womenswear", "accessories", "show", "creative"
]

def clean_html(value):
    value = unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()

def parse_date(value):
    if not value:
        return ""
    try:
        dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except Exception:
        return value

def get_text(element, names):
    for name in names:
        found = element.find(name)
        if found is not None and found.text:
            return found.text.strip()
    return ""

def get_link(item):
    for child in item:
        if child.tag.endswith("link"):
            href = child.attrib.get("href")
            if href:
                return href
            if child.text:
                return child.text.strip()
    return ""

def fetch_feed(feed):
    request = urllib.request.Request(
        feed["url"],
        headers={"User-Agent": "FashionIntelBot/1.0"}
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        content = response.read()

    root = ET.fromstring(content)
    results = []

    for item in root.iter():
        if not (item.tag.endswith("item") or item.tag.endswith("entry")):
            continue

        title = clean_html(get_text(item, ["title"]))
        link = get_link(item)

        description = (
            get_text(item, ["description", "summary", "content"])
            or get_text(item, ["{http://purl.org/rss/1.0/modules/content/}encoded"])
        )

        summary = clean_html(description)
        published = (
            get_text(item, ["pubDate", "published", "updated"])
        )

        if not title or not link:
            continue

        text = (title + " " + summary).lower()

        if not any(keyword in text for keyword in KEYWORDS):
            continue

        results.append({
            "title": title,
            "summary_en": summary[:500],
            "summary_zh": "",
            "source": feed["name"],
            "url": link,
            "published": parse_date(published),
            "category": feed["category"],
            "featured": False
        })

    return results

def main():
    articles = []
    errors = []

    for feed in FEEDS:
        try:
            items = fetch_feed(feed)
            articles.extend(items)
            print(f'{feed["name"]}: collected {len(items)}')
        except Exception as error:
            errors.append(f'{feed["name"]}: {error}')
            print(f'{feed["name"]}: failed - {error}')

        time.sleep(1)

    # Deduplicate by URL
    unique = {}
    for article in articles:
        unique[article["url"]] = article

    articles = list(unique.values())

    # Newest first
    articles.sort(
        key=lambda item: item["published"],
        reverse=True
    )

    articles = articles[:MAX_ITEMS]

    output = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "total": len(articles),
        "items": articles,
        "errors": errors
    }

    output_path = Path("data/news.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(output, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print(f"Saved {len(articles)} articles to {output_path}")

if __name__ == "__main__":
    main()
