import os, json, time, calendar, re, hashlib, concurrent.futures
import feedparser, requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

FEEDS = [
    ("تلفزيون سوريا", "https://syria.tv", "أخبار سوريا"),
    ("عنب بلدي", "https://enabbaladi.net", "أخبار سوريا"),
    ("وكالة سانا", "https://sana.sy", "أخبار سوريا"),
    ("الجزيرة", "https://aljazeera.net", "سياسة"),
    ("العربية", "https://alarabiya.net", "سياسة"),
    ("سكاي نيوز عربية", "https://skynewsarabia.com", "سياسة"),
    ("فرانس 24", "https://france24.com", "سياسة"),
    ("العربي الجديد", "https://alaraby.co.uk", "سياسة"),
    ("BBC عربي", "https://bbci.co.uk", "عالمي"),
    ("روسيا اليوم", "https://rt.com", "عالمي"),
    ("DW عربية", "https://dw.com", "عالمي"),
    ("وكالة الأناضول", "https://aa.com.tr", "عالمي"),
    ("CNBC عربية", "https://cnbcarabia.com", "اقتصاد"),
    ("الشرق بلومبرغ", "https://asharqbusiness.com", "اقتصاد"),
    ("الاقتصادية", "https://aleqt.com", "اقتصاد"),
    ("الطبي", "https://altibbi.com", "طب وصحة"),
    ("BBC صحة", "https://bbci.co.uk", "طب وصحة"),
    ("في الجول", "https://filgoal.com", "رياضة"),
    ("كووورة", "https://kooora.com", "رياضة"),
    ("beIN SPORTS", "https://beinsports.com", "رياضة"),
    ("التقنية بلا حدود", "https://unlimit-tech.com", "تكنولوجيا"),
    ("عالم التقنية", "https://tech-wd.com", "تكنولوجيا"),
    ("البوابة التقنية", "https://aitnews.com", "تكنولوجيا"),
    ("عربي بوست", "https://arabicpost.net", "تريندات منوعات"),
    ("سيدتي", "https://sayidaty.net", "تريندات منوعات"),
    ("فوشيا", "https://foochia.com", "تريندات منوعات"),
]

SYRIA_RE = re.compile(r"سوريا|سوري|دمشق|حلب|حمص|حماة|اللاذقية|طرطوس|إدلب|درعا|السويداء|دير الزور|الحسكة|الرقة|القنيطرة|تدمر|منبج|عفرين|الليرة السورية|سانا")

def get_best_image(row, url):
    if row.get("media_content"):
        u = row.media_content[0].get("url", "")
        if u.startswith("http"): return u
    if row.get("media_thumbnail"):
        u = row.media_thumbnail[0].get("url", "")
        if u.startswith("http"): return u
    for lk in row.get("links", []):
        if str(lk.get("type", "")).startswith("image/") and str(lk.get("href", "")).startswith("http"):
            return lk["href"]
    for enc in row.get("enclosures", []):
        if str(enc.get("type", "")).startswith("image/") and str(enc.get("href", "")).startswith("http"):
            return enc["href"]
    raw_html = row.get("summary", "") + " " + (row.get("content", [{}])[0].get("value", "") if row.get("content") else "")
    m = re.search(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', raw_html, re.I)
    if m:
        return m.group(1)
    return f"https://thum.io{url}"

def scrape_rates():
    old = {"usd": "مبيع 14,400 | شراء 14,200", "eur": "مبيع 15,750 | شراء 15,400", "gold": "1,150,000 ل.س"}
    if os.path.exists("rates.json"):
        try: old.update(json.load(open("rates.json", encoding="utf-8")))
        except Exception: pass
    hdr = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0"}
    try:
        r = requests.get("https://syria.tv", headers=hdr, timeout=15)
        txt = BeautifulSoup(r.text, "html.parser").get_text(" ", strip=True)
        u = re.search(r"دولار أمريكي\s*(\d[\d,.]+)\s*(\d[\d,.]+)", txt)
        e = re.search(r"يورو\s*(\d[\d,.]+)\s*(\d[\d,.]+)", txt)
        if u: old["usd"] = f"مبيع {u.group(1)} | شراء {u.group(2)}"
        if e: old["eur"] = f"مبيع {e.group(1)} | شراء {e.group(2)}"
    except Exception: pass
    try:
        rg = requests.get("https://sp-today.com", headers=hdr, timeout=12)
        mg = re.search(r"عيار\s*21.*?(\d{1,3}(?:,\d{3})+)", rg.text, re.S)
        if mg: old["gold"] = f"{mg.group(1)} ل.س"
    except Exception: pass
    old["updated"] = datetime.now(timezone.utc).isoformat()
    json.dump(old, open("rates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def pull_feed(item):
    src, link, cat = item
    out = []
    try:
        resp = requests.get(link, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}, timeout=12)
        parsed = feedparser.parse(resp.content)
        for row in parsed.entries[:15]:
            t = BeautifulSoup(row.get("title", ""), "html.parser").get_text(" ", strip=True)
            u = row.get("link", "").strip()
            if not t or not u: continue
            desc = BeautifulSoup(row.get("summary", row.get("description", "")), "html.parser").get_text(" ", strip=True)[:250]
            st = row.get("published_parsed") or row.get("updated_parsed")
            epoch = int(calendar.timegm(st)) if st else int(time.time())
            if epoch > int(time.time()) + 300:
                epoch = int(time.time())
            real_cat = "أخبار سوريا" if SYRIA_RE.search(t + " " + desc) else cat
            out.append({
                "id": hashlib.md5(u.encode()).hexdigest()[:12],
                "title": t, "summary": desc, "url": u,
                "image": get_best_image(row, u),
                "source": src, "category": real_cat, "ts": epoch,
                "iso": datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat()
            })
    except Exception: pass
    return out

def main():
    scrape_rates()
    os.makedirs("archive", exist_ok=True)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    path = f"archive/{day}.json"
    saved = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []
    seen = {x["id"]: x for x in saved}

    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        for batch in ex.map(pull_feed, FEEDS):
            for art in batch:
                if art["id"] not in seen:
                    saved.append(art)
                    seen[art["id"]] = art
                else:
                    if not seen[art["id"]].get("image") or "thum.io" in seen[art["id"]].get("image", ""):
                        seen[art["id"]]["image"] = art["image"]

    saved.sort(key=lambda x: x.get("ts", 0), reverse=True)
    json.dump(saved, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(saved[:300], open("news.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    days = sorted([f[:-5] for f in os.listdir("archive") if f.endswith(".json") and f != "index.json"], reverse=True)
    json.dump(days, open("archive/index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
for fn in ["news.json", f"archive/{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.json"]:
    if os.path.exists(fn):
        rows = json.load(open(fn, encoding="utf-8"))
        for r in rows:
            if not r.get("image") or "thum.io" in r.get("image", ""):
                try:
                    pg = requests.get(r["url"], headers={"User-Agent": "Mozilla/5.0"}, timeout=6).text
                    og = re.search(r'property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']', pg)
                    if og:
                        r["image"] = og.group(1)
                except Exception:
                    pass
        rows.sort(key=lambda x: x.get("ts", 0), reverse=True)
        json.dump(rows, open(fn, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
