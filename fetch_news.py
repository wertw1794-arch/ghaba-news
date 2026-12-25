import os, json, time, re, hashlib, concurrent.futures
import feedparser, requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

FEEDS = [
    ("تلفزيون سوريا", "https://syria.tv", "أخبار سوريا"),
    ("عنب بلدي", "https://enabbaladi.net", "أخبار سوريا"),
    ("الجزيرة", "https://aljazeera.net", "سياسة"),
    ("فرانس 24", "https://france24.com", "سياسة"),
    ("BBC عربي", "https://bbci.co.uk", "عالمي"),
    ("روسيا اليوم", "https://rt.com", "عالمي"),
    ("DW عربية", "https://dw.com", "عالمي"),
    ("CNBC عربية", "https://cnbcarabia.com", "اقتصاد"),
    ("الشرق بلومبرغ", "https://asharqbusiness.com", "اقتصاد"),
    ("الطبي", "https://altibbi.com", "طب وصحة"),
    ("BBC صحة", "https://bbci.co.uk", "طب وصحة"),
    ("في الجول", "https://filgoal.com", "رياضة"),
    ("كووورة", "https://kooora.com", "رياضة"),
    ("التقنية بلا حدود", "https://unlimit-tech.com", "تكنولوجيا"),
    ("عالم التقنية", "https://tech-wd.com", "تكنولوجيا"),
    ("عربي بوست", "https://arabicpost.net", "تريندات منوعات"),
    ("سيدتي", "https://sayidaty.net", "تريندات منوعات"),
]

def scrape_rates():
    old = {"usd": "14200 - 14400 ل.س", "eur": "15400 - 15750 ل.س", "gold": "1,150,000 ل.س"}
    if os.path.exists("rates.json"):
        try:
            with open("rates.json", "r", encoding="utf-8") as f:
                old.update(json.load(f))
        except Exception:
            pass
    hdr = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/124.0"}
    try:
        r = requests.get("https://syria.tv", headers=hdr, timeout=15)
        txt = BeautifulSoup(r.text, "html.parser").get_text(" ", strip=True)
        u = re.search(r"دولار أمريكي\s*(\d[\d,.]+)\s*(\d[\d,.]+)", txt)
        e = re.search(r"يورو\s*(\d[\d,.]+)\s*(\d[\d,.]+)", txt)
        g = re.search(r"عيار\s*21\s*(\d[\d,.]+)", txt)
        if u:
            old["usd"] = f"مبيع {u.group(1)} | شراء {u.group(2)}"
        if e:
            old["eur"] = f"مبيع {e.group(1)} | شراء {e.group(2)}"
        if g:
            old["gold"] = f"{g.group(1)} ل.س"
    except Exception:
        pass
    old["updated"] = datetime.now(timezone.utc).isoformat()
    with open("rates.json", "w", encoding="utf-8") as f:
        json.dump(old, f, ensure_ascii=False, indent=2)

def pull_feed(item):
    src, link, cat = item
    out = []
    try:
        resp = requests.get(link, headers={"User-Agent": "Mozilla/5.0"}, timeout=12)
        parsed = feedparser.parse(resp.content)
        for row in parsed.entries[:20]:
            t = row.get("title", "").strip()
            u = row.get("link", "").strip()
            if not t or not u:
                continue
            desc = BeautifulSoup(row.get("summary", row.get("description", "")), "html.parser").get_text(" ", strip=True)[:240]
            st = row.get("published_parsed") or row.get("updated_parsed")
            epoch = int(time.mktime(st)) if st else int(time.time())
            img = ""
            if row.get("media_content"):
                img = row.media_content[0].get("url", "")
            elif row.get("media_thumbnail"):
                img = row.media_thumbnail[0].get("url", "")
            out.append({
                "id": hashlib.md5(u.encode()).hexdigest()[:12],
                "title": t, "summary": desc, "url": u, "image": img,
                "source": src, "category": cat, "ts": epoch,
                "iso": datetime.fromtimestamp(epoch, tz=timezone.utc).isoformat()
            })
    except Exception:
        pass
    return out

def main():
    scrape_rates()
    os.makedirs("archive", exist_ok=True)
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    path = f"archive/{day}.json"
    saved = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else []
    seen = {x["id"] for x in saved}
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        for batch in ex.map(pull_feed, FEEDS):
            for art in batch:
                if art["id"] not in seen:
                    saved.append(art)
                    seen.add(art["id"])
    saved.sort(key=lambda x: x.get("ts", 0), reverse=True)
    json.dump(saved, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(saved[:250], open("news.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    days = sorted([f[:-5] for f in os.listdir("archive") if f.endswith(".json") and f != "index.json"], reverse=True)
    json.dump(days, open("archive/index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
try:
    r_gold = requests.get("https://sp-today.com", headers={"User-Agent": "Mozilla/5.0"}, timeout=12)
    m_gold = re.search(r"عيار\s*21.*?(\d{1,3}(?:,\d{3})+)", r_gold.text, re.S)
    if m_gold and os.path.exists("rates.json"):
        d_rates = json.load(open("rates.json", encoding="utf-8"))
        d_rates["gold"] = m_gold.group(1) + " ل.س"
        json.dump(d_rates, open("rates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
except Exception:
    pass
import calendar
for p in ["news.json", f"archive/{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.json"]:
    if os.path.exists(p):
        data = json.load(open(p, encoding="utf-8"))
        for a in data:
            if "iso" in a:
                a["ts"] = int(datetime.fromisoformat(a["iso"]).timestamp())
        data.sort(key=lambda x: x.get("ts", 0), reverse=True)
        json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
for fn in ["news.json", f"archive/{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.json"]:
    if os.path.exists(fn):
        rows = json.load(open(fn, encoding="utf-8"))
        for r in rows:
            if not r.get("image"):
                r["image"] = f"https://thum.io{r.get('url','')}"
        json.dump(rows, open(fn, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
