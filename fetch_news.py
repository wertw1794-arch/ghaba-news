import os, json, time, calendar, re, hashlib, concurrent.futures
import feedparser, requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0"}
SYRIA_RE = re.compile(r"سوريا|سوري|دمشق|حلب|حمص|حماة|اللاذقية|طرطوس|إدلب|درعا|السويداء|دير الزور|الحسكة|الرقة|القنيطرة|تدمر|منبج|عفرين|الليرة السورية|سانا")

FEEDS = [
    ("beIN SPORTS", "https://beinsports.com", "رياضة"),
    ("في الجول", "https://filgoal.com", "رياضة"),
    ("كووورة", "https://kooora.com", "رياضة"),
    ("يلا كورة", "https://yallakora.com", "رياضة"),
    ("العربية رياضة", "https://alarabiya.net", "رياضة"),
    ("BBC Sport", "https://bbci.co.uk", "رياضة"),
    ("Sky Sports", "https://skysports.com", "رياضة"),
    ("ESPN", "https://espn.com", "رياضة"),

    ("تلفزيون سوريا", "https://syria.tv", "أخبار سوريا"),
    ("عنب بلدي", "https://enabbaladi.net", "أخبار سوريا"),
    ("وكالة سانا", "https://sana.sy", "أخبار سوريا"),
    ("سوريا على طول", "https://syriadirect.org", "أخبار سوريا"),
    ("نورث برس", "https://npasyria.com", "أخبار سوريا"),
    ("حلب اليوم", "https://halabtodaytv.net", "أخبار سوريا"),

    ("الجزيرة نت", "https://aljazeera.net", "سياسة"),
    ("العربية", "https://alarabiya.net", "سياسة"),
    ("سكاي نيوز عربية", "https://skynewsarabia.com", "سياسة"),
    ("العربي الجديد", "https://alaraby.co.uk", "سياسة"),
    ("الشرق الأوسط", "https://aawsat.com", "سياسة"),
    ("القدس العربي", "https://alquds.co.uk", "سياسة"),

    ("BBC عربي", "https://bbci.co.uk", "عالمي"),
    ("فرانس 24", "https://france24.com", "عالمي"),
    ("DW عربية", "https://dw.com", "عالمي"),
    ("روسيا اليوم RT", "https://rt.com", "عالمي"),
    ("The Guardian", "https://theguardian.com", "عالمي"),
    ("NY Times", "https://nytimes.com", "عالمي"),

    ("الشرق بلومبرغ", "https://asharqbusiness.com", "اقتصاد"),
    ("CNBC عربية", "https://cnbcarabia.com", "اقتصاد"),
    ("الاقتصادية", "https://aleqt.com", "اقتصاد"),
    ("العربية أسواق", "https://alarabiya.net", "اقتصاد"),
    ("BBC Business", "https://bbci.co.uk", "اقتصاد"),
    ("Forbes", "https://forbes.com", "اقتصاد"),

    ("الطبي", "https://altibbi.com", "طب وصحة"),
    ("ويب طب", "https://webteb.com", "طب وصحة"),
    ("العربية صحة", "https://alarabiya.net", "طب وصحة"),
    ("BBC صحة", "https://bbci.co.uk", "طب وصحة"),
    ("Healthline", "https://healthline.com", "طب وصحة"),
    ("Medical News", "https://medicalnewstoday.com", "طب وصحة"),

    ("التقنية بلا حدود", "https://unlimit-tech.com", "تكنولوجيا"),
    ("البوابة التقنية", "https://aitnews.com", "تكنولوجيا"),
    ("عالم التقنية", "https://tech-wd.com", "تكنولوجيا"),
    ("عرب هاردوير", "https://arabhardware.net", "تكنولوجيا"),
    ("The Verge", "https://theverge.com", "تكنولوجيا"),
    ("TechCrunch", "https://techcrunch.com", "تكنولوجيا"),

    ("عربي بوست", "https://arabicpost.net", "تريندات منوعات"),
    ("سيدتي", "https://sayidaty.net", "تريندات منوعات"),
    ("أراجيك", "https://arageek.com", "تريندات منوعات"),
    ("رصيف 22", "https://raseef22.net", "تريندات منوعات"),
    ("العربية منوعات", "https://alarabiya.net", "تريندات منوعات"),
    ("BBC Culture", "https://bbc.com", "تريندات منوعات"),
]

def update_rates():
    rates = {"usd": "غير متاح", "eur": "غير متاح", "gold": "غير متاح"}
    if os.path.exists("rates.json"):
        try:
            rates.update(json.load(open("rates.json", encoding="utf-8")))
        except Exception:
            pass
    try:
        html = requests.get("https://t.me", headers=HDR, timeout=8).text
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
        api = "https://translate." + "googleapis.com" + "/translate_a/single"
        res = requests.get(api, params={"client": "gtx", "sl": "auto", "tl": "ar", "dt": "t", "q": text}, timeout=5).json()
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
        resp = requests.get(url, headers=HDR, timeout=5)
        parsed = feedparser.parse(resp.content)
        for row in parsed.entries[:3]:
            t = row.get("title", "").strip()
            u = row.get("link", "").strip()
            if not t or not u:
                continue
            d = BeautifulSoup(row.get("summary", row.get("description", "")), "html.parser").get_text(" ", strip=True)[:220]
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
    except Exception as e:
        print(f"Error in {src}: {e}")
    return out

if __name__ == "__main__":
    update_rates()
    batches = list(concurrent.futures.ThreadPoolExecutor(max_workers=40).map(grab_feed, FEEDS))
    mixed = [art for i in range(3) for b in batches if i < len(b) for art in [b[i]]]
    seen = set()
    unique = [x for x in mixed if not (x["id"] in seen or seen.add(x["id"]))][:200]
    print(f"Fetched {len(unique)} unique articles")

    if len(unique) > 0:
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
    else:
        print("Warning: 0 articles fetched, keeping existing news.json")
