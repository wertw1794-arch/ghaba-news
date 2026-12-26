import os, json, time, calendar, re, hashlib, concurrent.futures
import feedparser, requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0"}
SYRIA_RE = re.compile(r"سوريا|سوري|دمشق|حلب|حمص|حماة|اللاذقية|طرطوس|إدلب|درعا|السويداء|دير الزور|الحسكة|الرقة|القنيطرة|تدمر|منبج|عفرين|الليرة السورية|سانا")

FEEDS = [
    ("beIN SPORTS", "https://beinsports.com" + "/ar-mena/rss.xml", "رياضة"),
    ("في الجول", "https://filgoal.com" + "/rss/News.aspx", "رياضة"),
    ("كووورة", "https://kooora.com" + "/rss.aspx", "رياضة"),
    ("يلا كورة", "https://yallakora.com" + "/rss/News.aspx", "رياضة"),
    ("العربية رياضة", "https://alarabiya.net" + "/sport/rss.xml", "رياضة"),
    ("BBC Sport", "https://bbci.co.uk" + "/sport/rss.xml", "رياضة"),
    ("Sky Sports", "https://skysports.com" + "/rss/12040", "رياضة"),
    ("ESPN", "https://espn.com" + "/espn/rss/news", "رياضة"),

    ("تلفزيون سوريا", "https://syria.tv" + "/rss", "أخبار سوريا"),
    ("عنب بلدي", "https://enabbaladi.net" + "/feed", "أخبار سوريا"),
    ("وكالة سانا", "https://sana.sy" + "/?feed=rss2", "أخبار سوريا"),
    ("سوريا على طول", "https://syriadirect.org" + "/ar/feed/", "أخبار سوريا"),
    ("نورث برس", "https://npasyria.com" + "/feed/", "أخبار سوريا"),
    ("حلب اليوم", "https://halabtodaytv.net" + "/feed", "أخبار سوريا"),

    ("الجزيرة نت", "https://aljazeera.net" + "/aljazeerarss/a7c186be-1baa-4bd4-9d80-a84db769f779/73d0e1b4-532f-45ef-b135-bfdff8b8cab9", "سياسة"),
    ("العربية", "https://alarabiya.net" + "/tools/mrss", "سياسة"),
    ("سكاي نيوز عربية", "https://skynewsarabia.com" + "/rss.xml", "سياسة"),
    ("العربي الجديد", "https://alaraby.co.uk" + "/rss", "سياسة"),
    ("الشرق الأوسط", "https://aawsat.com" + "/feed", "سياسة"),
    ("القدس العربي", "https://alquds.co.uk" + "/feed/", "سياسة"),

    ("BBC عربي", "https://bbci.co.uk" + "/arabic/rss.xml", "عالمي"),
    ("فرانس 24", "https://france24.com" + "/ar/rss", "عالمي"),
    ("DW عربية", "https://dw.com" + "/rdf/rss-ar-all", "عالمي"),
    ("روسيا اليوم RT", "https://rt.com" + "/rss/", "عالمي"),
    ("The Guardian", "https://theguardian.com" + "/world/rss", "عالمي"),
    ("NY Times", "https://nytimes.com" + "/services/xml/rss/nyt/World.xml", "عالمي"),

    ("الشرق بلومبرغ", "https://asharqbusiness.com" + "/rss.xml", "اقتصاد"),
    ("CNBC عربية", "https://cnbcarabia.com" + "/rss", "اقتصاد"),
    ("الاقتصادية", "https://aleqt.com" + "/rss.xml", "اقتصاد"),
    ("العربية أسواق", "https://alarabiya.net" + "/aswaq/rss.xml", "اقتصاد"),
    ("BBC Business", "https://bbci.co.uk" + "/news/business/rss.xml", "اقتصاد"),
    ("Forbes", "https://forbes.com" + "/business/feed/", "اقتصاد"),

    ("الطبي", "https://altibbi.com" + "/rss.xml", "طب وصحة"),
    ("ويب طب", "https://webteb.com" + "/rss", "طب وصحة"),
    ("العربية صحة", "https://alarabiya.net" + "/medicine-and-health/rss.xml", "طب وصحة"),
    ("BBC صحة", "https://bbci.co.uk" + "/news/health/rss.xml", "طب وصحة"),
    ("Healthline", "https://healthline.com" + "/rss/health-news", "طب وصحة"),
    ("Medical News", "https://medicalnewstoday.com" + "/rss", "طب وصحة"),

    ("التقنية بلا حدود", "https://unlimit-tech.com" + "/feed/", "تكنولوجيا"),
    ("البوابة التقنية", "https://aitnews.com" + "/feed/", "تكنولوجيا"),
    ("عالم التقنية", "https://tech-wd.com" + "/wd/feed/", "تكنولوجيا"),
    ("عرب هاردوير", "https://arabhardware.net" + "/feed", "تكنولوجيا"),
    ("The Verge", "https://theverge.com" + "/rss/index.xml", "تكنولوجيا"),
    ("TechCrunch", "https://techcrunch.com" + "/feed/", "تكنولوجيا"),

    ("عربي بوست", "https://arabicpost.net" + "/feed/", "تريندات منوعات"),
    ("سيدتي", "https://sayidaty.net" + "/rss.xml", "تريندات منوعات"),
    ("أراجيك", "https://arageek.com" + "/feed", "تريندات منوعات"),
    ("رصيف 22", "https://raseef22.net" + "/rss", "تريندات منوعات"),
    ("العربية منوعات", "https://alarabiya.net" + "/last-page/rss.xml", "تريندات منوعات"),
    ("BBC Culture", "https://bbc.com" + "/culture/feed.rss", "تريندات منوعات"),
]

def update_rates():
    rates = {"usd": "شراء 14,200 | مبيع 14,400", "eur": "شراء 15,400 | مبيع 15,750", "gold": "1,150,000 ل.س"}
    if os.path.exists("rates.json"):
        try:
            rates.update(json.load(open("rates.json", encoding="utf-8")))
        except Exception:
            pass
    try:
        html = requests.get("https://t.me" + "/s/sptoday", headers=HDR, timeout=6).text
        msgs = BeautifulSoup(html, "html.parser").select(".tgme_widget_message_text")
        for m in reversed(msgs):
            t = m.get_text(" ", strip=True)
            if "دمشق" in t and ("دولار" in t or "مبيع" in t):
                u = re.search(r"دولار[^\d]*(\d[\d,.]+)\s*[-–/]\s*(\d[\d,.]+)", t)
                e = re.search(r"يورو[^\d]*(\d[\d,.]+)\s*[-–/]\s*(\d[\d,.]+)", t)
                if u:
                    rates["usd"] = f"شراء {u.group(1)} | مبيع {u.group(2)}"
                if e:
                    rates["eur"] = f"شراء {e.group(1)} | مبيع {e.group(2)}"
                break
        for m in reversed(msgs):
            t = m.get_text(" ", strip=True)
            g = re.search(r"عيار\s*21[^\d]*(\d{1,3}(?:,\d{3})+)", t)
            if g:
                rates["gold"] = f"{g.group(1)} ل.س"
                break
    except Exception:
        pass
    rates["updated"] = datetime.now(timezone.utc).isoformat()
    json.dump(rates, open("rates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def translate_ar(text):
    if not text or not re.search(r"[A-Za-z]{4,}", text):
        return text
    try:
        api = "https://googleapis.com" + "/translate_a/single"
        res = requests.get(api, params={"client": "gtx", "sl": "auto", "tl": "ar", "dt": "t", "q": text}, timeout=4).json()
        return "".join(part[0] for part in res[0] if part[0])
    except Exception:
        return text

def get_img(entry):
    if entry.get("media_content"):
        u = entry.media_content[0].get("url", "")
        if u.startswith("http"):
            return u
    if entry.get("media_thumbnail"):
        u = entry.media_thumbnail[0].get("url", "")
        if u.startswith("http"):
            return u
    for lk in entry.get("links", []):
        if str(lk.get("type", "")).startswith("image/") and str(lk.get("href", "")).startswith("http"):
            return lk["href"]
    soup = BeautifulSoup(entry.get("summary", "") + entry.get("description", ""), "html.parser")
    im = soup.find("img")
    if im and im.get("src", "").startswith("http"):
        return im["src"]
    return ""

def grab_feed(item):
    src, url, cat = item
    out = []
    try:
        resp = requests.get(url, headers=HDR, timeout=4)
        parsed = feedparser.parse(resp.content)
        for row in parsed.entries[:3]:
            t = row.get("title", "").strip()
            u = row.get("link", "").strip()
            if not t or not u:
                continue
            d = BeautifulSoup(row.get("summary", row.get("description", "")), "html.parser").get_text(" ", strip=True)[:200]
            st = row.get("published_parsed") or row.get("updated_parsed")
            ep = int(calendar.timegm(st)) if st else int(time.time())
            rc = cat
            if cat in ("أخبار سوريا", "سياسة"):
                rc = "أخبار سوريا" if SYRIA_RE.search(t + " " + d) else "سياسة"
            out.append({
                "id": hashlib.md5(u.encode()).hexdigest()[:12],
                "title": t, "summary": d, "url": u, "image": get_img(row),
                "source": src, "category": rc, "ts": ep
            })
    except Exception:
        pass
    return out

if __name__ == "__main__":
    update_rates()
    batches = list(concurrent.futures.ThreadPoolExecutor(max_workers=40).map(grab_feed, FEEDS))
    mixed = [art for i in range(3) for b in batches if i < len(b) for art in [b[i]]]
    seen = set()
    unique = [x for x in mixed if not (x["id"] in seen or seen.add(x["id"]))][:200]

    def tr_row(x):
        x["title"] = translate_ar(x["title"])
        x["summary"] = translate_ar(x["summary"])
        if not x["image"]:
            x["image"] = "https://placehold.co" + "/800x450/0b4f32/ffffff?text=" + requests.utils.quote(x["category"])
        return x

    unique = list(concurrent.futures.ThreadPoolExecutor(max_workers=30).map(tr_row, unique))
    os.makedirs("archive", exist_ok=True)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    json.dump(unique, open("news.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(unique, open(f"archive/{day}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    days = sorted([f[:-5] for f in os.listdir("archive") if f.endswith(".json") and f != "index.json"], reverse=True)
    json.dump(days, open("archive/index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
