import os, json, time, calendar, re, hashlib, concurrent.futures
import feedparser, requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

HDR = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept-Language": "ar,en-US;q=0.9,en;q=0.8",
    "Cache-Control": "no-cache"
}

SYRIA_RE = re.compile(r"سوريا|سوري|دمشق|حلب|حمص|حماة|اللاذقية|طرطوس|إدلب|درعا|السويداء|دير الزور|الحسكة|الرقة|القنيطرة|تدمر|منبج|عفرين|الليرة السورية|سانا")

FEEDS = [
    ("beIN SPORTS", "https://www.beinsports.com/ar-mena/rss.xml", "رياضة"),
    ("في الجول", "https://www.filgoal.com/rss/News.aspx", "رياضة"),
    ("كووورة", "https://www.kooora.com/rss.aspx", "رياضة"),
    ("يلا كورة", "https://www.yallakora.com/rss/News.aspx", "رياضة"),
    ("العربية رياضة", "https://www.alarabiya.net/sport/rss.xml", "رياضة"),
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/rss.xml", "رياضة"),
    ("Autosport F1", "https://www.autosport.com/rss/f1/news/", "رياضة"),
    ("ESPN NBA", "https://www.espn.com/espn/rss/nba/news", "رياضة"),
    ("ATP Tennis", "https://www.atptour.com/en/media/rss-feed/xml-feed", "رياضة"),

    ("تلفزيون سوريا", "https://www.syria.tv/rss", "أخبار سوريا"),
    ("عنب بلدي", "https://www.enabbaladi.net/feed", "أخبار سوريا"),
    ("وكالة سانا", "https://sana.sy/?feed=rss2", "أخبار سوريا"),
    ("سوريا على طول", "https://syriadirect.org/ar/feed/", "أخبار سوريا"),
    ("نورث برس", "https://npasyria.com/feed/", "أخبار سوريا"),
    ("حلب اليوم", "https://halabtodaytv.net/feed", "أخبار سوريا"),

    ("الجزيرة نت", "https://www.aljazeera.net/aljazeerarss/a7c186be-1baa-4bd4-9d80-a84db769f779/73d0e1b4-532f-45ef-b135-bfdff8b8cab9", "سياسة"),
    ("الجزيرة عاجل", "https://www.aljazeera.net/xml/rss/all.xml", "سياسة"),
    ("العربية", "https://www.alarabiya.net/tools/mrss", "سياسة"),
    ("سكاي نيوز عربية", "https://www.skynewsarabia.com/rss.xml", "سياسة"),
    ("العربي الجديد", "https://www.alaraby.co.uk/rss", "سياسة"),
    ("الشرق الأوسط", "https://aawsat.com/feed", "سياسة"),
    ("القدس العربي", "https://www.alquds.co.uk/feed/", "سياسة"),

    ("BBC عربي", "https://feeds.bbci.co.uk/arabic/rss.xml", "عالمي"),
    ("فرانس 24", "https://www.france24.com/ar/rss", "عالمي"),
    ("DW عربية", "https://rss.dw.com/rdf/rss-ar-all", "عالمي"),
    ("روسيا اليوم RT", "https://arabic.rt.com/rss/", "عالمي"),
    ("The Guardian", "https://www.theguardian.com/world/rss", "عالمي"),
    ("NY Times", "https://rss.nytimes.com/services/xml/rss/nyt/World.xml", "عالمي"),

    ("الشرق بلومبرغ", "https://asharqbusiness.com/rss.xml", "اقتصاد"),
    ("CNBC عربية", "https://www.cnbcarabia.com/rss", "اقتصاد"),
    ("الاقتصادية", "https://www.aleqt.com/rss.xml", "اقتصاد"),
    ("العربية أسواق", "https://www.alarabiya.net/aswaq/rss.xml", "اقتصاد"),
    ("BBC Business", "https://feeds.bbci.co.uk/news/business/rss.xml", "اقتصاد"),
    ("Forbes", "https://www.forbes.com/business/feed/", "اقتصاد"),

    ("الجزيرة صحة", "https://www.aljazeera.net/aljazeerarss/3c66e3fb-a5e0-4790-91be-ddb05ec17198/4e9f594a-03af-4696-ab98-880c58cd6718", "طب وصحة"),
    ("BBC Health", "https://feeds.bbci.co.uk/news/health/rss.xml", "طب وصحة"),
    ("Medical News Today", "https://www.medicalnewstoday.com/rss", "طب وصحة"),
    ("ScienceDaily Health", "https://www.sciencedaily.com/rss/top/health.xml", "طب وصحة"),
    ("WHO News", "https://www.who.int/rss-feeds/news-english.xml", "طب وصحة"),
    ("NIH Health", "https://www.nih.gov/news-events/news-releases/feed.xml", "طب وصحة"),
    ("CNN Health", "http://rss.cnn.com/rss/edition_health.rss", "طب وصحة"),

    ("التقنية بلا حدود", "https://www.unlimit-tech.com/feed/", "تكنولوجيا"),
    ("البوابة التقنية", "https://aitnews.com/feed/", "تكنولوجيا"),
    ("عالم التقنية", "https://www.tech-wd.com/wd/feed/", "تكنولوجيا"),
    ("عرب هاردوير", "https://arabhardware.net/feed", "تكنولوجيا"),
    ("The Verge", "https://www.theverge.com/rss/index.xml", "تكنولوجيا"),
    ("TechCrunch", "https://techcrunch.com/feed/", "تكنولوجيا"),

    ("عربي بوست", "https://arabicpost.net/feed/", "تريندات منوعات"),
    ("سيدتي", "https://www.sayidaty.net/rss.xml", "تريندات منوعات"),
    ("أراجيك", "https://www.arageek.com/feed", "تريندات منوعات"),
    ("رصيف 22", "https://raseef22.net/rss", "تريندات منوعات"),
    ("العربية منوعات", "https://www.alarabiya.net/last-page/rss.xml", "تريندات منوعات"),
    ("BBC Culture", "https://www.bbc.com/culture/feed.rss", "تريندات منوعات"),
]

def fmt_pair(val_str):
    try:
        val = float(val_str.replace(",", ""))
        if val >= 1000:
            new_val = val / 100.0
            old_val = int(round(val))
        else:
            new_val = val
            old_val = int(round(val * 100))
        return f"{new_val:,.2f} جديدة | {old_val:,} قديمة"
    except Exception:
        return f"{val_str} ل.س"

def update_rates():
    rates = {"usd": "غير متاح", "eur": "غير متاح", "gold": "غير متاح"}
    if os.path.exists("rates.json"):
        try:
            rates.update(json.load(open("rates.json", encoding="utf-8")))
        except Exception:
            pass

    usd_found = False
    eur_found = False
    gold_found = False

    try:
        r = requests.get("https://syfatora.com/currency", headers=HDR, timeout=10)
        if r.ok:
            txt = BeautifulSoup(r.text, "html.parser").get_text(" ", strip=True)
            m_usd = re.search(r"(\d[\d,.]*)\s*ل\.س\s*لكل\s*دولار\s*أمريكي", txt)
            if not m_usd:
                m_usd = re.search(r"الدولار\s*الأمريكي\s*=\s*(\d[\d,.]*)\s*ل\.س\s*\(جديدة\)", txt)
            if m_usd:
                rates["usd"] = fmt_pair(m_usd.group(1))
                usd_found = True

            m_eur = re.search(r"اليورو\s*(\d[\d,.]*)\s*ل\.س", txt)
            if m_eur:
                rates["eur"] = fmt_pair(m_eur.group(1))
                eur_found = True
    except Exception as e:
        print("syfatora currency error:", e)

    if not usd_found:
        try:
            r2 = requests.get("https://syfatora.com/currency/usd-to-syp", headers=HDR, timeout=10)
            if r2.ok:
                txt2 = BeautifulSoup(r2.text, "html.parser").get_text(" ", strip=True)
                m_u2 = re.search(r"1\s*الدولار\s*الأمريكي\s*=\s*(\d[\d,.]*)\s*ل\.س\s*\(جديدة\)", txt2)
                if m_u2:
                    rates["usd"] = fmt_pair(m_u2.group(1))
                    usd_found = True
        except Exception:
            pass

    try:
        rg = requests.get("https://syfatora.com/gold", headers=HDR, timeout=10)
        if rg.ok:
            gtxt = BeautifulSoup(rg.text, "html.parser").get_text(" ", strip=True)
            mg = re.search(r"عيار\s*21[^\d]*(\d[\d,.]+)\s*ل\.س", gtxt)
            if mg:
                rates["gold"] = f"{mg.group(1)} ل.س"
                gold_found = True
    except Exception as e:
        print("syfatora gold error:", e)

    if not (usd_found and eur_found):
        try:
            sp = requests.get("https://sp-today.com/", headers=HDR, timeout=10)
            if sp.ok:
                sptxt = BeautifulSoup(sp.text, "html.parser").get_text(" ", strip=True)
                if not usd_found:
                    mu = re.search(r"الدولار\s*الأمريكي[^\d]*(\d[\d,.]+)[^\d]+(\d[\d,.]+)", sptxt)
                    if mu:
                        rates["usd"] = fmt_pair(mu.group(2))
                        usd_found = True
                if not eur_found:
                    me = re.search(r"اليورو[^\d]*(\d[\d,.]+)[^\d]+(\d[\d,.]+)", sptxt)
                    if me:
                        rates["eur"] = fmt_pair(me.group(2))
                        eur_found = True
        except Exception:
            pass

    if not gold_found:
        try:
            spg = requests.get("https://sp-today.com/gold", headers=HDR, timeout=10)
            if spg.ok:
                gtxt = BeautifulSoup(spg.text, "html.parser").get_text(" ", strip=True)
                mg = re.search(r"عيار\s*21[^\d]*(\d{1,3}(?:,\d{3})+)", gtxt)
                if mg:
                    rates["gold"] = f"{mg.group(1)} ل.س"
                    gold_found = True
        except Exception:
            pass

    if not gold_found:
        try:
            pma = requests.get("https://pma.gov.sy/prices", headers=HDR, timeout=10)
            if pma.ok:
                ptxt = BeautifulSoup(pma.text, "html.parser").get_text(" ", strip=True)
                mg = re.search(r"21[^\d]*(\d{1,3}(?:,\d{3})+)", ptxt)
                if mg:
                    rates["gold"] = f"{mg.group(1)} ل.س"
        except Exception:
            pass

    rates["updated"] = datetime.now(timezone.utc).isoformat()
    json.dump(rates, open("rates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("Updated rates:", rates)

def translate_ar(text):
    if not text or not re.search(r"[A-Za-z]{4,}", text):
        return text
    try:
        api = "https://translate." + "googleapis.com/translate_a/single"
        chunks = [text[i:i+1500] for i in range(0, min(len(text), 4500), 1500)]
        out_parts = []
        for ch in chunks:
            res = requests.get(api, params={"client": "gtx", "sl": "auto", "tl": "ar", "dt": "t", "q": ch}, timeout=6).json()
            out_parts.append("".join(part[0] for part in res[0] if part[0]))
        return "".join(out_parts)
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

def fetch_article_page(url, fallback_text):
    if len(fallback_text) >= 600 or not url:
        return fallback_text
    try:
        r = requests.get(url, headers=HDR, timeout=5)
        if not r.ok:
            return fallback_text
        soup = BeautifulSoup(r.text, "html.parser")
        for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form", "iframe"]):
            tag.decompose()
        container = soup.find("article") or soup.find("main") or soup.body
        if not container:
            return fallback_text
        paras = []
        for p in container.find_all("p"):
            txt = p.get_text(" ", strip=True)
            if len(txt) > 45 and not re.search(r"(اشترك|تابعنا|حقوق النشر|جميع الحقوق|اقرأ أيضاً|مواضيع ذات صلة|cookies|privacy policy|subscribe)", txt, re.I):
                paras.append(txt)
        sep = chr(10) + chr(10)
        scraped = sep.join(paras[:15]).strip()
        if len(scraped) > len(fallback_text):
            return scraped[:4000]
    except Exception:
        pass
    return fallback_text

def extract_full_text(row):
    parts = []
    sep = chr(10)
    if row.get("content"):
        for c in row.get("content", []):
            val = c.get("value", "")
            if val:
                parts.append(BeautifulSoup(val, "html.parser").get_text(sep, strip=True))
    raw_sum = row.get("summary", row.get("description", ""))
    if raw_sum:
        parts.append(BeautifulSoup(raw_sum, "html.parser").get_text(sep, strip=True))
    best = max(parts, key=len) if parts else ""
    clean = re.sub(r"\n{3,}", sep + sep, best).strip()
    return clean

def grab_feed(item):
    src, url, cat = item
    out = []
    try:
        sep = "&" if "?" in url else "?"
        fresh_url = f"{url}{sep}_t={int(time.time())}"
        resp = requests.get(fresh_url, headers=HDR, timeout=7)
        parsed = feedparser.parse(resp.content)
        if not parsed.entries:
            parsed = feedparser.parse(url)
        entries = list(parsed.entries)
        entries.sort(key=lambda r: calendar.timegm(r.get("published_parsed") or r.get("updated_parsed") or time.gmtime(0)), reverse=True)
        limit = 5 if cat == "طب وصحة" else 4
        for row in entries[:limit]:
            t = row.get("title", "").strip()
            u = row.get("link", "").strip()
            if not t or not u:
                continue
            rss_text = extract_full_text(row)
            short_summary = rss_text.replace(chr(10), " ")[:220]
            st = row.get("published_parsed") or row.get("updated_parsed")
            ep = int(calendar.timegm(st)) if st else int(time.time())
            rc = cat
            if cat in ("أخبار سوريا", "سياسة"):
                rc = "أخبار سوريا" if SYRIA_RE.search(t + " " + short_summary) else "سياسة"
            out.append({
                "id": hashlib.md5(u.encode()).hexdigest()[:12],
                "title": t,
                "summary": short_summary,
                "content": rss_text,
                "url": u,
                "image": get_img(row),
                "source": src,
                "category": rc,
                "ts": ep
            })
    except Exception as e:
        print(f"Error in {src}: {e}")
    return out

if __name__ == "__main__":
    update_rates()
    batches = list(concurrent.futures.ThreadPoolExecutor(max_workers=40).map(grab_feed, FEEDS))
    all_arts = [art for b in batches for art in b]
    all_arts.sort(key=lambda x: x["ts"], reverse=True)
    seen = set()
    unique = [x for x in all_arts if not (x["id"] in seen or seen.add(x["id"]))][:250]
    print(f"Fetched {len(unique)} unique articles")

    if len(unique) > 0:
        def enrich_and_tr(x):
            x["content"] = fetch_article_page(x["url"], x["content"])
            x["title"] = translate_ar(x["title"])
            x["summary"] = translate_ar(x["summary"])
            x["content"] = translate_ar(x["content"])
            return x

        unique = list(concurrent.futures.ThreadPoolExecutor(max_workers=35).map(enrich_and_tr, unique))
        os.makedirs("archive", exist_ok=True)
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        json.dump(unique, open("news.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        json.dump(unique, open(f"archive/{day}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        days = sorted([f[:-5] for f in os.listdir("archive") if f.endswith(".json") and f != "index.json"], reverse=True)
        json.dump(days, open("archive/index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    else:
        print("Warning: 0 articles fetched, keeping existing news.json")
