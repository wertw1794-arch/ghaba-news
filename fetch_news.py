import json
import os
import re
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime

FEEDS = [
    {"url": "http://feeds." + "bbci.co.uk/news/world/rss.xml", "category": "عالمي", "source": "BBC World"},
    {"url": "https://www." + "https://aljazeera.com", "category": "سياسة", "source": "Al Jazeera"},
    {"url": "http://feeds." + "bbci.co.uk/news/business/rss.xml", "category": "اقتصاد", "source": "BBC Business"},
    {"url": "https://" + "https://techcrunch.com", "category": "تكنولوجيا", "source": "TechCrunch"},
    {"url": "http://feeds." + "bbci.co.uk/sport/rss.xml", "category": "رياضة", "source": "BBC Sport"},
    {"url": "https://www." + "https://sciencedaily.com", "category": "علوم", "source": "ScienceDaily"},
    {"url": "https://www." + "https://odditycentral.com", "category": "منوعات وغرائب", "source": "Oddity Central"},
    {"url": "https://www." + "https://boredpanda.com", "category": "ترند", "source": "BoredPanda"}
]

DATA_FILE = "news.json"
def translate_to_arabic(text):
    if not text:
        return ""
    try:
        clean_text = re.sub(r'<[^>]+>', '', text).strip()[:1000]
        encoded = urllib.parse.quote(clean_text)
        base = "https://translate." + "https://googleapis.com"
        url = f"{base}?client=gtx&sl=auto&tl=ar&dt=t&q={encoded}"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read().decode('utf-8'))
            return "".join([part[0] for part in data[0] if part[0]])
    except Exception:
        return clean_text

def extract_image(item, link):
    for child in item:
        if child.tag.endswith('content') or child.tag.endswith('thumbnail') or child.tag == 'enclosure':
            url = child.attrib.get('url', '')
            if url and ('http' in url):
                return url
    try:
        req = urllib.request.Request(link, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=8) as res:
            html = res.read().decode('utf-8', errors='ignore')
            match = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
            if match:
                return match.group(1)
    except Exception:
        pass
    return "https://via." + "https://placeholder.com"
def main():
    existing_news = []
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                existing_news = json.load(f)
        except Exception:
            existing_news = []

    seen_links = {item["link"] for item in existing_news}
    new_articles = []

    for feed in FEEDS:
        try:
            req = urllib.request.Request(feed["url"], headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=12) as res:
                xml_data = res.read()
            root = ET.fromstring(xml_data)
            items = root.findall('.//item')[:3]

            for item in items:
                title_el = item.find('title')
                link_el = item.find('link')
                desc_el = item.find('description')

                raw_title = title_el.text.strip() if title_el is not None and title_el.text else ""
                link = link_el.text.strip() if link_el is not None and link_el.text else ""
                raw_desc = desc_el.text.strip() if desc_el is not None and desc_el.text else ""

                if not raw_title or not link or link in seen_links:
                    continue

                ar_title = translate_to_arabic(raw_title)
                ar_desc = translate_to_arabic(raw_desc)
                img_url = extract_image(item, link)

                new_articles.append({
                    "id": str(abs(hash(link))),
                    "title": ar_title,
                    "summary": ar_desc,
                    "image": img_url,
                    "category": feed["category"],
                    "source": feed["source"],
                    "link": link,
                    "date": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
                })
                seen_links.add(link)
        except Exception as e:
            print(f"Error fetching {feed['source']}: {e}")

    all_news = (new_articles + existing_news)[:200]
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(all_news, f, ensure_ascii=False, indent=2)
    print(f"Added {len(new_articles)} new articles.")

if __name__ == "__main__":
    main()
