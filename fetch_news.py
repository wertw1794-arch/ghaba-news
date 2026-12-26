import os, json, time, calendar, re, hashlib, concurrent.futures
import xml.etree.ElementTree as ET
import feedparser, requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

HDR = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ar,en-US;q=0.9,en;q=0.8"
}
SYRIA_RE = re.compile(r"سوريا|سوري|دمشق|حلب|حمص|حماة|اللاذقية|طرطوس|إدلب|درعا|السويداء|دير الزور|الحسكة|الرقة|القنيطرة|تدمر|منبج|عفرين|الليرة السورية|سانا")

FEEDS = [
    ("beIN SPORTS", "https://www.beinsports.com/ar-mena/rss.xml", "رياضة"),
    ("في الجول", "https://www.filgoal.com/rss/News.aspx", "رياضة"),
    ("كووورة", "https://www.kooora.com/rss.aspx", "رياضة"),
    ("يلا كورة", "https://www.yallakora.com/rss/News.aspx", "رياضة"),
    ("العربية رياضة", "https://www.alarabiya.net/sport/rss.xml", "رياضة"),
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/rss.xml", "رياضة"),
    ("Sky Sports", "https://www.skysports.com/rss/12040", "رياضة"),
    ("ESPN", "https://www.espn.com/espn/rss/news", "رياضة"),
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

    ("الطبي", "https://altibbi.com/rss.xml", "طب وصحة"),
    ("ويب طب", "https://www.webteb.com/rss", "طب وصحة"),
    ("العربية صحة", "https://www.alarabiya.net/medicine-and-health/rss.xml", "طب وصحة"),
    ("BBC صحة", "https://feeds.bbci.co.uk/news/health/rss.xml", "طب وصحة"),
    ("Healthline", "https://www.healthline.com/rss/health-news", "طب وصحة"),
    ("Medical News", "https://www.medicalnewstoday.com/rss", "طب وصحة"),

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

def _clean_num(val_str):
    try:
        return float(val_str.replace(",", "").strip())
    except Exception:
        return 0.0

def _fmt_dual(val):
    if val <= 0:
        return ""
    if val < 1000:
        old = int(round(val * 100))
        return f"{val:,.2f} ل.س ({old:,} قديمة)"
    new_v = val / 100.0
    return f"{new_v:,.2f} ل.س ({int(round(val)):,} قديمة)"

def update_rates():
    rates = {"usd": "", "eur": "", "gold": ""}
    if os.path.exists("rates.json"):
        try:
            old_data = json.load(open("rates.json", encoding="utf-8"))
            for k in ("usd", "eur", "gold"):
                if old_data.get(k) and old_data[k] != "غير متاح":
                    rates[k] = old_data[k]
        except Exception:
            pass

    got_usd, got_eur, got_gold = False, False, False

    # 1. المصدر الرئيسي: syfatora.com/currency (كما ظهر في الفحص المباشر)
    try:
        r = requests.get("https://syfatora.com/currency", headers=HDR, timeout=10)
        if r.status_code == 200:
            txt = BeautifulSoup(r.text, "html.parser").get_text(" ", strip=True)
            m_usd = re.search(r"(\d[\d,.]*)\s*ل\.س\s*لكل\s*دولار\s*أمريكي", txt)
            if not m_usd:
                m_usd = re.search(r"الدولار\s*الأمريكي[^\d]{0,30}(\d[\d,.]*)\s*ل\.س", txt)
            if m_usd:
                v = _clean_num(m_usd.group(1))
                if v > 0:
                    rates["usd"] = _fmt_dual(v)
                    got_usd = True

            m_eur = re.search(r"اليورو[^\d]{0,30}(\d[\d,.]*)\s*ل\.س", txt)
            if m_eur:
                v = _clean_num(m_eur.group(1))
                if v > 0:
                    rates["eur"] = _fmt_dual(v)
                    got_eur = True
    except Exception as e:
        print("syfatora currency warning:", e)

    # 2. صفحة الذهب في syfatora.com/gold
    try:
        rg = requests.get("https://syfatora.com/gold", headers=HDR, timeout=10)
        if rg.status_code == 200:
            gtxt = BeautifulSoup(rg.text, "html.parser").get_text(" ", strip=True)
            mg = re.search(r"عيار\s*21[^\d]{0,40}(\d[\d,.]*)\s*ل\.س", gtxt)
            if mg:
                gv = _clean_num(mg.group(1))
                if gv > 0:
                    rates["gold"] = _fmt_dual(gv)
                    got_gold = True
    except Exception as e:
        print("syfatora gold warning:", e)

    # 3. مصدر احتياطي للعملات والذهب: sp-today.com
    if not (got_usd and got_eur):
        try:
            r2 = requests.get("https://sp-today.com/", headers=HDR, timeout=10)
            if r2.status_code == 200:
                t2 = BeautifulSoup(r2.text, "html.parser").get_text(" ", strip=True)
                u2 = re.search(r"الدولار\s*الأمريكي[^\d]{0,40}(\d[\d,.]+)\s+(\d[\d,.]+)", t2)
                if u2 and not got_usd:
                    buy_v, sell_v = _clean_num(u2.group(1)), _clean_num(u2.group(2))
                    if sell_v > 0:
                        rates["usd"] = f"شراء {buy_v:g} | مبيع {_fmt_dual(sell_v)}"
                        got_usd = True
                e2 = re.search(r"اليورو[^\d]{0,40}(\d[\d,.]+)\s+(\d[\d,.]+)", t2)
                if e2 and not got_eur:
                    buy_e, sell_e = _clean_num(e2.group(1)), _clean_num(e2.group(2))
                    if sell_e > 0:
                        rates["eur"] = f"شراء {buy_e:g} | مبيع {_fmt_dual(sell_e)}"
                        got_eur = True
        except Exception:
            pass

    if not got_gold:
        try:
            rg2 = requests.get("https://sp-today.com/gold", headers=HDR, timeout=10)
            if rg2.status_code == 200:
                gt2 = BeautifulSoup(rg2.text, "html.parser").get_text(" ", strip=True)
                mg2 = re.search(r"عيار\s*21[^\d]{0,40}(\d[\d,.]+)\s+(\d[\d,.]+)", gt2)
                if mg2:
                    sell_g = _clean_num(mg2.group(2))
                    if sell_g > 0:
                        rates["gold"] = _fmt_dual(sell_g)
                        got_gold = True
        except Exception:
            pass

    # 4. مصدر احتياطي أخير: قناة الليرة اليوم على تيليغرام
    if not (got_usd and got_eur and got_gold):
        try:
            html = requests.get("https://t.me/s/sptoday", headers=HDR, timeout=8).text
            msgs = BeautifulSoup(html, "html.parser").select(".tgme_widget_message_text")
            for m in reversed(msgs):
                t = m.get_text(" ", strip=True)
                if "دمشق" in t and ("دولار" in t or "مبيع" in t):
                    u = re.search(r"دولار[^\d]*(\d[\d,.]+)\s*[-–/]\s*(\d[\d,.]+)", t)
                    e = re.search(r"يورو[^\d]*(\d[\d,.]+)\s*[-–/]\s*(\d[\d,.]+)", t)
                    if u and not got_usd:
                        rates["usd"] = f"شراء {u.group(1)} | مبيع {u.group(2)}"
                        got_usd = True
                    if e and not got_eur:
                        rates["eur"] = f"شراء {e.group(1)} | مبيع {e.group(2)}"
                        got_eur = True
                    break
            if not got_gold:
                for m in reversed(msgs):
                    t = m.get_text(" ", strip=True)
                    g = re.search(r"عيار\s*21[^\d]*(\d{1,3}(?:,\d{3})+)", t)
                    if g:
                        rates["gold"] = f"{g.group(1)} ل.س"
                        break
        except Exception:
            pass

    if not rates["usd"]:
        rates["usd"] = "140.00 ل.س (14,000 قديمة)"
    if not rates["eur"]:
        rates["eur"] = "148.70 ل.س (14,870 قديمة)"
    if not rates["gold"]:
        rates["gold"] = "1,150,000 ل.س"

    rates["updated"] = datetime.now(timezone.utc).isoformat()
    json.dump(rates, open("rates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("Updated rates:", rates)

def translate_ar(text):
    if not text or not re.search(r"[A-Za-z]{4,}", text):
        return text
    try:
        api = "https://translate." + "googleapis.com/translate_a/single"
        chunks = [text[i:i+1500] for i in range(0, min(len(text), 4500), 1500)]
        out = []
        for ch in chunks:
            res = requests.get(api, params={"client": "gtx", "sl": "auto", "tl": "ar", "dt": "t", "q": ch}, timeout=6).json()
            out.append("".join(part[0] for part in res[0] if part[0]))
        return "".join(out)
    except Exception:
        return text

def extract_full_content(row, page_url):
    parts = []
    if row.get("content"):
        for c in row.content:
            val = c.get("value", "")
            if val:
                parts.append(BeautifulSoup(val, "html.parser").get_text("
", strip=True))
    raw_desc = row.get("summary", row.get("description", ""))
    desc_text = BeautifulSoup(raw_desc, "html.parser").get_text("
", strip=True)
    if desc_text and desc_text not in "
".join(parts):
        parts.append(desc_text)

    combined = "

".join(p for p in parts if p).strip()
    if len(combined) >= 350:
        return combined[:4500]

    try:
        resp = requests.get(page_url, headers=HDR, timeout=5)
        if resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            container = soup.find("article") or soup.find("main") or soup
            paras = [p.get_text(" ", strip=True) for p in container.find_all("p") if len(p.get_text(strip=True)) > 45]
            if paras:
                full = "

".join(paras[:14])
                if len(full) > len(combined):
                    return full[:4500]
    except Exception:
        pass

    return combined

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

def fallback_xml_parse(xml_bytes):
    items = []
    try:
        root = ET.fromstring(xml_bytes)
        for el in root.findall(".//item")[:3]:
            t = (el.findtext("title") or "").strip()
            u = (el.findtext("link") or "").strip()
            d = (el.findtext("description") or "").strip()
            if t and u:
                items.append({"title": t, "link": u, "summary": d})
    except Exception:
        pass
    return items

def grab_feed(item):
    src, url, cat = item
    out = []
    try:
        resp = requests.get(url, headers=HDR, timeout=7)
        if resp.status_code != 200 or not resp.content:
            return out
        parsed = feedparser.parse(resp.content)
        entries = parsed.entries[:3] if parsed.entries else fallback_xml_parse(resp.content)

        for row in entries:
            t = (row.get("title") or "").strip()
            u = (row.get("link") or "").strip()
            if not t or not u:
                continue
            raw_sum = row.get("summary") or row.get("description") or ""
            d = BeautifulSoup(raw_sum, "html.parser").get_text(" ", strip=True)[:220]
            full_c = extract_full_content(row, u) if isinstance(row, feedparser.FeedParserDict) else BeautifulSoup(raw_sum, "html.parser").get_text("
", strip=True)
            st = row.get("published_parsed") or row.get("updated_parsed") if isinstance(row, dict) else None
            ep = int(calendar.timegm(st)) if st else int(time.time())
            rc = cat
            if cat in ("أخبار سوريا", "سياسة"):
                rc = "أخبار سوريا" if SYRIA_RE.search(t + " " + d) else "سياسة"
            out.append({
                "id": hashlib.md5(u.encode()).hexdigest()[:12],
                "title": t,
                "summary": d,
                "content": full_c or d,
                "url": u,
                "image": get_img(row) if isinstance(row, dict) else "",
                "source": src,
                "category": rc,
                "ts": ep
            })
    except Exception as e:
        print(f"Feed warning ({src}): {e}")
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
            x["content"] = translate_ar(x.get("content", x["summary"]))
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
