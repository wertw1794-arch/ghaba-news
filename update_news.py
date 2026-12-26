import json
import hashlib
import html
import re
import time
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

SOURCES = [
    ("https://sana.sy/feed/", "وكالة سانا", "أخبار سوريا"),
    ("https://www.enabbaladi.net/feed", "عنب بلدي", "أخبار سوريا"),
    ("https://www.france24.com/ar/rss", "فرانس 24", "عالمي"),
    ("https://feeds.bbci.co.uk/arabic/rss.xml", "BBC عربي", "عالمي"),
    ("https://www.theguardian.com/world/rss", "The Guardian", "عالمي"),
    ("https://techcrunch.com/feed/", "TechCrunch", "تكنولوجيا"),
    ("https://www.sciencedaily.com/rss/health_medicine.xml", "ScienceDaily", "طب وصحة"),
]

OUTPUT = Path("news.json")
MAX_ARTICLES = 300

HEADERS = {
    "User-Agent": "GhabaNewsRSS/1.0"
}


def clean(text):
    text = html.unescape(text or "")
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def timestamp(value):
    if not value:
        return int(time.time())

    try:
        return int(parsedate_to_datetime(value).timestamp())
    except Exception:
        pass

    try:
        return int(
            datetime.fromisoformat(
                value.replace("Z", "+00:00")
            ).timestamp()
        )
    except Exception:
        return int(time.time())


def get_text(element, names):
    for name in names:
        child = element.find(name)

        if child is not None and child.text:
            return child.text.strip()

    return ""


def fetch_source(url, source, category):
    request = urllib.request.Request(url, headers=HEADERS)

    with urllib.request.urlopen(request, timeout=20) as response:
        data = response.read(5_000_000)

    root = ET.fromstring(data)

    items = root.findall(".//item")

    atom = False

    if not items:
        atom = True
        items = root.findall("{http://www.w3.org/2005/Atom}entry")

    results = []

    for item in items[:40]:
        if atom:
            ns = "{http://www.w3.org/2005/Atom}"

            title = get_text(item, [ns + "title"])
            summary = get_text(
                item,
                [ns + "summary", ns + "content"]
            )

            link_element = item.find(ns + "link")

            link = (
                link_element.attrib.get("href", "")
                if link_element is not None
                else ""
            )

            published = get_text(
                item,
                [ns + "published", ns + "updated"]
            )

        else:
            title = get_text(item, ["title"])
            summary = get_text(
                item,
                ["description", "{http://purl.org/rss/1.0/modules/content/}encoded"]
            )
            link = get_text(item, ["link"])
            published = get_text(item, ["pubDate"])

        title = clean(title)
        summary = clean(summary)

        if not title or not link.startswith(("http://", "https://")):
            continue

        image = ""

        enclosure = item.find("enclosure")

        if enclosure is not None:
            candidate = enclosure.attrib.get("url", "")

            if candidate.startswith("http"):
                image = candidate

        if not image:
            match = re.search(
                r'<img[^"\']+',
                summary,
                re.I
            )

            if match:
                image = match.group(1)

        ts = timestamp(published)

        article_id = hashlib.sha256(
            link.encode("utf-8")
        ).hexdigest()[:12]

        results.append({
            "id": article_id,
            "title": title,
            "summary": summary[:1200],
            "url": link,
            "image": image,
            "source": source,
            "category": category,
            "ts": ts,
            "date": datetime.fromtimestamp(
                ts,
                timezone.utc
            ).strftime("%Y-%m-%d")
        })

    return results


def main():
    articles = []

    if OUTPUT.exists():
        try:
            previous = json.loads(OUTPUT.read_text(encoding="utf-8"))

            if isinstance(previous, list):
                articles.extend(previous)
        except Exception:
            pass

    successful = 0

    for url, source, category in SOURCES:
        try:
            found = fetch_source(url, source, category)
            articles.extend(found)
            successful += 1
            print(f"OK: {source}: {len(found)}")
        except Exception as error:
            print(f"ERROR: {source}: {error}")

    if successful == 0:
        print("No sources updated. Preserving existing news.")
        return

    unique = {}

    for article in articles:
        if not isinstance(article, dict):
            continue

        key = article.get("url") or article.get("id")

        if not key:
            continue

        if key not in unique:
            unique[key] = article

    articles = sorted(
        unique.values(),
        key=lambda item: int(item.get("ts", 0)),
        reverse=True
    )[:MAX_ARTICLES]

    OUTPUT.write_text(
        json.dumps(
            articles,
            ensure_ascii=False,
            indent=2
        ),
        encoding="utf-8"
    )

    print(f"Saved {len(articles)} articles")


if __name__ == "__main__":
    main()
