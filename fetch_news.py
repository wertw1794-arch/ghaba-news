import json
import os
import re
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

FEEDS = [
    {"url": "http://feeds." + "bbci.co.uk/news/world/rss.xml", "category": "عالمي", "source": "BBC World"},
    {"url": "https://www." + "https://aljazeera.com", "category": "سياسة", "source": "Al Jazeera"},
    {"url": "http://feeds." + "bbci.co.uk/news/business/rss.xml", "category": "اقتصاد", "source": "BBC Business"},
    {"url": "https://" + "https://techcrunch.com", "category": "تكنولوجيا", "source": "TechCrunch"},
    {"url": "http://feeds." + "bbci.co.uk/sport/rss.xml", "category": "رياضة", "source": "BBC Sport"},
    {"url": "http://feeds." + "bbci.co.uk/news/science_and_environment/rss.xml", "category": "علوم", "source": "BBC Science"},
    {"url": "http://feeds." + "bbci.co.uk/news/health/rss.xml", "category": "طب وصحة", "source": "BBC Health"},
    {"url": "https://www." + "https://odditycentral.com", "category": "منوعات وغرائب", "source": "Oddity Central"},
    {"url": "https://www." + "https://theverge.com", "category": "ترند", "source": "The Verge"}
]

DATA_FILE = "news.json"
RATES_FILE = "rates.json"
def translate_ar(text):
    if not text:
        return ""
    clean_text = re.sub(r'<[^>]+>', ' ', text)
    clean_text = re.sub(r'\s+', ' ', clean_text).strip()
    if not clean_text:
        return ""
    chunks = [clean_text[i:i+900] for i in range(0, min(len(clean_text), 2700), 900)]
    translated_parts = []
    base = "https://translate." + "https://googleapis.com"
    for chunk in chunks:
        try:
            encoded = urllib.parse.quote(chunk)
            url = f"{base}?client=gtx&sl=auto&tl=ar&dt=t&q={encoded}"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=10) as res:
                data = json.loads(res.read().decode('utf-8'))
                translated_parts.append("".join([p[0] for p in data[0] if p[0]]))
        except Exception:
            translated_parts.append(chunk)
    return " ".join(translated_parts)

def fetch_full_article(link, fallback_desc):
    try:
        req = urllib.request.Request(link, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as res:
            html = res.read().decode('utf-8', errors='ignore')
            img_match = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', html, re.I)
            img_url = img_match.group(1) if img_match else ""
            paragraphs = re.findall(r'<p[^>]*>(.*?)</p>', html, re.S | re.I)
            clean_p = []
            for p in paragraphs:
                txt = re.sub(r'<[^>]+>', '', p).strip()
                if len(txt) > 65 and not any(w in txt.lower() for w in ['cookie', 'subscribe', 'sign up', 'copyright', 'javascript']):
                    clean_p.append(txt)
            full_text = "\n\n".join(clean_p[:8])
            return (full_text if len(full_text) > 150 else fallback_desc), img_url
    except Exception:
        return fallback_desc, ""
def update_rates():
    rates = {"usd_syp": "—", "eur_syp": "—", "gold_21": "—", "updated": ""}
    try:
        site_url = "https://" + "syfatora.com/"
        req = urllib.request.Request(site_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=12) as res:
            html = res.read().decode('utf-8', errors='ignore')
            text = re.sub(r'<[^>]+>', ' ', html)
            text = re.sub(r'\s+', ' ', text)

            usd_m = re.search(r'الدولار اليوم\s*([\d,.]+)\s*ل\.س جديدة\s*([\d,.]+)\s*ل\.س قديمة', text)
            if usd_m:
                rates["usd_syp"] = f"{usd_m.group(1)} جديدة ({usd_m.group(2)} قديمة)"

            eur_m = re.search(r'اليورو\s*([\d,.]+)\s*ل\.س', text)
            if eur_m:
                rates["eur_syp"] = f"{eur_m.group(1)} ل.س"

            gold_m = re.search(r'ذهب عيار 21\s*([\d,.]+)\s*ل\.س', text)
            if gold_m:
                rates["gold_21"] = f"{gold_m.group(1)} ل.س"
    except Exception as e:
        print("Error fetching syfatora:", e)

    damascus_now = datetime.now(timezone(timedelta(hours=3)))
    rates["updated"] = damascus_now.strftime("%H:%M")
    with open(RATES_FILE, "w", encoding="utf-8") as f:
        json.dump(rates, f, ensure_ascii=False, indent=2)

def main():
    update_rates()
    existing_news = []
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                existing_news = [n for n in json.load(f) if re.search(r'[\u0600-\u06FF]', n.get("title", ""))]
        except Exception:
            existing_news = []
    seen_links = {item["link"] for item in existing_news}
    new_articles = []
    fallback_img = "https://via." + "https://placeholder.com"

    for feed in FEEDS:
        try:
            req = urllib.request.Request(feed["url"], headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=12) as res:
                root = ET.fromstring(res.read())
            items = root.findall('.//item')[:4] + root.findall('.//{http://w3.org}entry')[:4]
            for item in items[:4]:
                t_el = item.find('title') or item.find('{http://w3.org}title')
                l_el = item.find('link') or item.find('{http://w3.org}link')
                d_el = item.find('description') or item.find('{http://w3.org}summary')
                raw_title = t_el.text.strip() if t_el is not None and t_el.text else ""
                link = (l_el.text.strip() if l_el is not None and l_el.text else (l_el.attrib.get('href', '') if l_el is not None else ""))
                raw_desc = d_el.text.strip() if d_el is not None and d_el.text else ""
                if not raw_title or not link or link in seen_links:
                    continue
                full_en, og_img = fetch_full_article(link, raw_desc)
                ar_title = translate_ar(raw_title)
                ar_full = translate_ar(full_en)
                rss_img = ""
                for c in item:
                    if c.tag.endswith(('content', 'thumbnail', 'enclosure')) and 'http' in c.attrib.get('url', ''):
                        rss_img = c.attrib['url']
                        break
                new_articles.append({
                    "id": str(abs(hash(link))),
                    "title": ar_title,
                    "summary": ar_full,
                    "image": og_img or rss_img or fallback_img,
                    "category": feed["category"],
                    "source": feed["source"],
                    "link": link,
                    "date": datetime.now(timezone(timedelta(hours=3))).strftime("%Y-%m-%d %H:%M")
                })
                seen_links.add(link)
        except Exception as e:
            print(f"Error {feed['source']}: {e}")

    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump((new_articles + existing_news)[:250], f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
