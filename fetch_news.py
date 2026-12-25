import json
import os
import time
import re
import feedparser
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import hashlib
import concurrent.futures

RSS_FEEDS = [
    {"name": "الجزيرة نت", "url": "https://aljazeera.net" + "/aljazeerarss/a7c186be-1baa-4bd4-9d80-a84db769f779/73d0e1b4-532f-45ef-b135-bfdff8b8cab9", "category": "أخبار عامة"},
    {"name": "العربية", "url": "https://alarabiya.net" + "/tools/mrss", "category": "أخبار عامة"},
    {"name": "سكاي نيوز عربية", "url": "https://skynewsarabia.com" + "/rss.xml", "category": "أخبار عامة"},
    {"name": "BBC عربي", "url": "https://bbci.co.uk" + "/arabic/rss.xml", "category": "أخبار دولية"},
    {"name": "روسيا اليوم RT", "url": "https://rt.com" + "/rss/", "category": "أخبار دولية"},
    {"name": "فرانس 24", "url": "https://france24.com" + "/ar/rss", "category": "أخبار دولية"},
    {"name": "DW عربية", "url": "https://dw.com" + "/rdf/rss-ar-all", "category": "أخبار دولية"},
    {"name": "سي إن إن بالعربية", "url": "https://cnn.com" + "/api/v1/rss/rss.xml", "category": "أخبار دولية"},
    {"name": "وكالة الأناضول", "url": "https://aa.com.tr" + "/ar/rss/default?cat=live", "category": "أخبار دولية"},
    {"name": "العربي الجديد", "url": "https://alaraby.co.uk" + "/rss", "category": "أخبار عامة"},
    {"name": "القدس العربي", "url": "https://alquds.co.uk" + "/feed/", "category": "أخبار عامة"},
    {"name": "الشرق الأوسط", "url": "https://aawsat.com" + "/feed", "category": "أخبار عامة"},
    {"name": "إندبندنت عربية", "url": "https://independentarabia.com" + "/rss.xml", "category": "أخبار عامة"},
    {"name": "تلفزيون سوريا", "url": "https://syria.tv" + "/rss", "category": "أخبار محلية"},
    {"name": "عنب بلدي", "url": "https://enabbaladi.net" + "/feed", "category": "أخبار محلية"},
    {"name": "وكالة سانا", "url": "https://sana.sy" + "/?feed=rss2", "category": "أخبار محلية"},
    {"name": "النهار اللبنانية", "url": "https://annahar.com" + "/rss", "category": "أخبار إقليمية"},
    {"name": "الغد الأردنية", "url": "https://alghad.com" + "/feed/", "category": "أخبار إقليمية"},
    {"name": "اليوم السابع", "url": "https://youm7.com" + "/rss/SectionRss?SectionID=65", "category": "أخبار إقليمية"},
    {"name": "عربي بوست", "url": "https://arabicpost.net" + "/feed/", "category": "تريندات منوعات"},
    {"name": "فوشيا", "url": "https://foochia.com" + "/feed", "category": "تريندات منوعات"},
    {"name": "سيدتي", "url": "https://sayidaty.net" + "/rss.xml", "category": "تريندات منوعات"},
    {"name": "القيادي", "url": "https://alqiyady.com" + "/rss.xml", "category": "تريندات منوعات"},
    {"name": "الشرق بلومبرغ", "url": "https://asharqbusiness.com" + "/rss.xml", "category": "اقتصاد"},
    {"name": "CNBC عربية", "url": "https://cnbcarabia.com" + "/rss", "category": "اقتصاد"},
    {"name": "الاقتصادية", "url": "https://aleqt.com" + "/rss.xml", "category": "اقتصاد"},
    {"name": "التقنية بلا حدود", "url": "https://unlimit-tech.com" + "/feed/", "category": "تكنولوجيا"},
    {"name": "البوابة العربية للأخبار التقنية", "url": "https://aitnews.com" + "/feed/", "category": "تكنولوجيا"},
    {"name": "عالم التقنية", "url": "https://tech-wd.com" + "/wd/feed/", "category": "تكنولوجيا"},
    {"name": "أراجيك تك", "url": "https://arageek.com" + "/tech/feed", "category": "تكنولوجيا"},
    {"name": "في الجول", "url": "https://filgoal.com" + "/rss/News.aspx", "category": "رياضة"},
    {"name": "كووورة", "url": "https://kooora.com" + "/rss.aspx", "category": "رياضة"},
    {"name": "beIN SPORTS", "url": "https://beinsports.com" + "/ar-mena/rss.xml", "category": "رياضة"}
]

ARCHIVE_DIR = "archive"
MAIN_NEWS_FILE = "news.json"

def clean_html(raw_html):
    if not raw_html:
        return ""
    return BeautifulSoup(raw_html, "html.parser").get_text(separator=" ", strip=True)

def extract_image(entry):
    if 'media_content' in entry and entry.media_content:
        return entry.media_content[0].get('url', '')
    if 'media_thumbnail' in entry and entry.media_thumbnail:
        return entry.media_thumbnail[0].get('url', '')
    if 'links' in entry:
        for link in entry.links:
            if link.get('type', '').startswith('image/'):
                return link.get('href', '')
    if 'summary' in entry:
        img = BeautifulSoup(entry.summary, "html.parser").find("img")
        if img and img.get("src"):
            return img["src"]
    return ""

def generate_id(url):
    return hashlib.md5(url.encode('utf-8')).hexdigest()[:12]

def update_rates():
    try:
        res = requests.get("https://syfatora.com", headers={"User-Agent": "Mozilla/5.0"}, timeout=12)
        txt = BeautifulSoup(res.text, "html.parser").get_text(" ", strip=True)
        usd = re.search(r"الدولار اليوم\s*([\d,.]+)\s*ل\.س جديدة\s*([\d,.]+)\s*ل\.س قديمة", txt)
        eur = re.search(r"اليورو\s*([\d,.]+)\s*ل\.س", txt)
        g21 = re.search(r"ذهب عيار 21\s*([\d,.]+)\s*ل\.س", txt)
        rates_data = {
            "usd": f"{usd.group(1)} جديدة ({usd.group(2)} قديمة)" if usd else "غير متوفر",
            "eur": f"{eur.group(1)} ل.س" if eur else "غير متوفر",
            "gold": f"{g21.group(1)} ل.س" if g21 else "غير متوفر",
            "updated": datetime.now().strftime("%Y-%m-%d %H:%M")
        }
        with open("rates.json", "w", encoding="utf-8") as f:
            json.dump(rates_data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"تعذر تحديث الأسعار: {e}")

def fetch_single_feed(feed_info):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) GhabaNewsBot/1.0"}
    fetched_items = []
    try:
        response = requests.get(feed_info["url"], headers=headers, timeout=12)
        feed = feedparser.parse(response.content)
        for entry in feed.entries[:25]:
            title = entry.get("title", "").strip()
            link = entry.get("link", "").strip()
            if not title or not link:
                continue

            summary = clean_html(entry.get("summary", entry.get("description", "")))
            if len(summary) > 250:
                summary = summary[:247] + "..."

            pub_struct = entry.get("published_parsed") or entry.get("updated_parsed")
            ts = int(time.mktime(pub_struct)) if pub_struct else int(time.time())
            pub_time = datetime.fromtimestamp(ts).strftime("%H:%M")

            fetched_items.append({
                "id": generate_id(link),
                "title": title,
                "summary": summary,
                "url": link,
                "image": extract_image(entry),
                "source": feed_info["name"],
                "category": feed_info["category"],
                "time": pub_time,
                "ts": ts
            })
    except Exception as e:
        print(f"تعذر الجلب من {feed_info['name']}: {e}")
    return fetched_items

def fetch_and_save():
    update_rates()
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    today_str = datetime.now().strftime("%Y-%m-%d")
    daily_file_path = os.path.join(ARCHIVE_DIR, f"{today_str}.json")

    existing_articles = []
    if os.path.exists(daily_file_path):
        with open(daily_file_path, "r", encoding="utf-8") as f:
            existing_articles = json.load(f)

    existing_ids = {item["id"] for item in existing_articles}

    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
        results = executor.map(fetch_single_feed, RSS_FEEDS)

    for items in results:
        for article in items:
            if article["id"] not in existing_ids:
                article["date"] = today_str
                existing_articles.append(article)
                existing_ids.add(article["id"])

    # ترتيب جميع الأخبار تنازلياً من الأحدث إلى الأقدم
    existing_articles.sort(key=lambda x: x.get("ts", 0), reverse=True)

    with open(daily_file_path, "w", encoding="utf-8") as f:
        json.dump(existing_articles, f, ensure_ascii=False, indent=2)

    with open(MAIN_NEWS_FILE, "w", encoding="utf-8") as f:
        json.dump(existing_articles[:250], f, ensure_ascii=False, indent=2)

    available_dates = sorted(
        [f.replace(".json", "") for f in os.listdir(ARCHIVE_DIR) if f.endswith(".json") and f != "index.json"],
        reverse=True
    )
    with open(os.path.join(ARCHIVE_DIR, "index.json"), "w", encoding="utf-8") as f:
        json.dump(available_dates, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    fetch_and_save()
