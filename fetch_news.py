import json
import os
import feedparser
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import hashlib

# مصادر الأخبار
RSS_FEEDS = [
    {"name": "الجزيرة", "url": "https://aljazeera.net", "category": "أخبار عامة"},
    {"name": "العربية", "url": "https://alarabiya.net", "category": "سياسة واقتصاد"},
    {"name": "التقنية بلا حدود", "url": "https://unlimit-tech.com", "category": "تكنولوجيا"},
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
    if 'summary' in entry:
        img = BeautifulSoup(entry.summary, "html.parser").find("img")
        if img and img.get("src"):
            return img["src"]
    return ""

def generate_id(url):
    return hashlib.md5(url.encode('utf-8')).hexdigest()[:12]

def fetch_and_save():
    os.makedirs(ARCHIVE_DIR, exist_ok=True)
    today_str = datetime.now().strftime("%Y-%m-%d")
    daily_file_path = os.path.join(ARCHIVE_DIR, f"{today_str}.json")

    # تحميل أخبار اليوم السابقة إن وجدت لمنع التكرار
    existing_articles = []
    if os.path.exists(daily_file_path):
        with open(daily_file_path, "r", encoding="utf-8") as f:
            existing_articles = json.load(f)

    existing_ids = {item["id"] for item in existing_articles}
    headers = {"User-Agent": "GhabaNewsBot/1.0"}

    for feed_info in RSS_FEEDS:
        try:
            response = requests.get(feed_info["url"], headers=headers, timeout=15)
            feed = feedparser.parse(response.content)

            for entry in feed.entries:
                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                if not title or not link:
                    continue

                art_id = generate_id(link)
                if art_id in existing_ids:
                    continue

                summary = clean_html(entry.get("summary", entry.get("description", "")))
                if len(summary) > 250:
                    summary = summary[:247] + "..."

                article = {
                    "id": art_id,
                    "title": title,
                    "summary": summary,
                    "url": link,
                    "image": extract_image(entry),
                    "source": feed_info["name"],
                    "category": feed_info["category"],
                    "date": today_str
                }
                existing_articles.insert(0, article)
                existing_ids.add(art_id)
        except Exception as e:
            print(f"خطأ في مصدر {feed_info['name']}: {e}")

    # 1. حفظ ملف الأرشيف الخاص بتاريخ اليوم (مثل: archive/2026-12-25.json)
    with open(daily_file_path, "w", encoding="utf-8") as f:
        json.dump(existing_articles, f, ensure_ascii=False, indent=2)

    # 2. تحديث ملف الأخبار الرئيسية (news.json) ليقرأه index.html مباشرة
    with open(MAIN_NEWS_FILE, "w", encoding="utf-8") as f:
        json.dump(existing_articles[:50], f, ensure_ascii=False, indent=2)

    # 3. تحديث فهرس التواريخ المتاحة للزوار (archive/index.json)
    available_dates = sorted(
        [f.replace(".json", "") for f in os.listdir(ARCHIVE_DIR) if f.endswith(".json") and f != "index.json"],
        reverse=True
    )
    with open(os.path.join(ARCHIVE_DIR, "index.json"), "w", encoding="utf-8") as f:
        json.dump(available_dates, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    fetch_and_save()
