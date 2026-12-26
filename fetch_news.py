import os, json, time, calendar, re, hashlib, concurrent.futures
import feedparser, requests
from bs4 import BeautifulSoup
from datetime import datetime, timezone

FEEDS = [
    # 1. قسم أخبار سوريا (25 مصدراً سورياً ومحلياً موثوقاً)
    ("تلفزيون سوريا", "https://syria.tv" + "/rss", "أخبار سوريا"),
    ("عنب بلدي", "https://enabbaladi.net" + "/feed", "أخبار سوريا"),
    ("وكالة سانا", "https://sana.sy" + "/?feed=rss2", "أخبار سوريا"),
    ("سوريا على طول", "https://syriadirect.org" + "/ar/feed/", "أخبار سوريا"),
    ("الوطن أون لاين", "https://alwatanonline.com" + "/feed/", "أخبار سوريا"),
    ("أثر برس", "https://atharpress.com" + "/feed/", "أخبار سوريا"),
    ("تشرين", "https://news.sy" + "/?feed=rss2", "أخبار سوريا"),
    ("الثورة", "https://thawra.sy" + "/?feed=rss2", "أخبار سوريا"),
    ("نورث برس", "https://npasyria.com" + "/feed/", "أخبار سوريا"),
    ("هاوار نيوز", "https://hawarnews.com" + "/ar/rss", "أخبار سوريا"),
    ("زمان الوصل", "https://zamanalwsl.net" + "/rss.php", "أخبار سوريا"),
    ("بلدي نيوز", "https://baladi-news.com" + "/ar/rss", "أخبار سوريا"),
    ("حلب اليوم", "https://halabtodaytv.net" + "/feed", "أخبار سوريا"),
    ("راديو الكل", "https://radioalkul.com" + "/feed/", "أخبار سوريا"),
    ("روزنة", "https://rozana.fm" + "/ar/rss.xml", "أخبار سوريا"),
    ("السويداء 24", "https://suwayda24.com" + "/?feed=rss2", "أخبار سوريا"),
    ("درعا 24", "https://daraa24.org" + "/feed/", "أخبار سوريا"),
    ("دير الزور 24", "https://deirezzor24.net" + "/feed/", "أخبار سوريا"),
    ("فرات بوست", "https://furatpost.net" + "/feed/", "أخبار سوريا"),
    ("الخابور", "https://alkhabour.com" + "/feed/", "أخبار سوريا"),
    ("شام إف إم", "https://sham.fm" + "/rss", "أخبار سوريا"),
    ("المدينة إف إم", "https://almadinafm.com" + "/feed/", "أخبار سوريا"),
    ("سيريانيوز", "https://syria-news.com" + "/rss.php", "أخبار سوريا"),
    ("الاقتصادي السوري", "https://aliqtisadi.com" + "/feed/", "أخبار سوريا"),
    ("بزنس 2 بزنس سوريا", "https://b2b-sy.com" + "/rss", "أخبار سوريا"),

    # 2. قسم سياسة (25 مصدراً سياسياً عربياً ودولياً موثوقاً)
    ("الجزيرة نت", "https://aljazeera.net" + "/aljazeerarss/a7c186be-1baa-4bd4-9d80-a84db769f779/73d0e1b4-532f-45ef-b135-bfdff8b8cab9", "سياسة"),
    ("العربية", "https://alarabiya.net" + "/tools/mrss", "سياسة"),
    ("سكاي نيوز عربية", "https://skynewsarabia.com" + "/rss.xml", "سياسة"),
    ("العربي الجديد", "https://alaraby.co.uk" + "/rss", "سياسة"),
    ("الشرق الأوسط", "https://aawsat.com" + "/feed", "سياسة"),
    ("القدس العربي", "https://alquds.co.uk" + "/feed/", "سياسة"),
    ("إندبندنت عربية", "https://independentarabia.com" + "/rss.xml", "سياسة"),
    ("عربي 21", "https://arabi21.com" + "/Rss", "سياسة"),
    ("النهار اللبنانية", "https://annahar.com" + "/rss", "سياسة"),
    ("الأخبار اللبنانية", "https://al-akhbar.com" + "/rss", "سياسة"),
    ("المدن", "https://almodon.com" + "/rss", "سياسة"),
    ("الغد الأردنية", "https://alghad.com" + "/feed/", "سياسة"),
    ("الرأي الأردنية", "https://alrai.com" + "/rss", "سياسة"),
    ("القبس الكويتية", "https://alqabas.com" + "/rss", "سياسة"),
    ("الراي الكويتية", "https://alraimedia.com" + "/rss", "سياسة"),
    ("الخليج الإماراتية", "https://alkhaleej.ae" + "/rss.xml", "سياسة"),
    ("البيان الإماراتية", "https://albayan.ae" + "/1.452?ot=ot.AjaxPageLayout", "سياسة"),
    ("عكاظ السعودية", "https://okaz.com.sa" + "/rss", "سياسة"),
    ("الرياض السعودية", "https://alriyadh.com" + "/rss.xml", "سياسة"),
    ("الشروق المصرية", "https://shorouknews.com" + "/rss", "سياسة"),
    ("المصري اليوم", "https://almasryalyoum.com" + "/rss/rssfeeds", "سياسة"),
    ("اليوم السابع", "https://youm7.com" + "/rss/SectionRss?SectionID=65", "سياسة"),
    ("الميادين", "https://almayadeen.net" + "/rss", "سياسة"),
    ("الحرة", "https://alhurra.com" + "/api/z/rq_t_eq_p", "سياسة"),
    ("مونت كارلو الدولية", "https://mc-doualiya.com" + "/rss", "سياسة"),

    # 3. قسم عالمي (25 مصدراً دولياً موثوقاً)
    ("BBC عربي", "https://bbci.co.uk" + "/arabic/rss.xml", "عالمي"),
    ("فرانس 24", "https://france24.com" + "/ar/rss", "عالمي"),
    ("DW عربية", "https://dw.com" + "/rdf/rss-ar-all", "عالمي"),
    ("روسيا اليوم RT", "https://rt.com" + "/rss/", "عالمي"),
    ("وكالة الأناضول", "https://aa.com.tr" + "/ar/rss/default?cat=live", "عالمي"),
    ("وكالة سبوتنيك", "https://sputnikarabic.ae" + "/export/rss2/archive/index.xml", "عالمي"),
    ("سي إن إن بالعربية", "https://cnn.com" + "/api/v1/rss/rss.xml", "عالمي"),
    ("يورونيوز عربي", "https://euronews.com" + "/rss", "عالمي"),
    ("تلفزيون الصين CGTN", "https://cgtn.com" + "/rss/index.xml", "عالمي"),
    ("أخبار الأمم المتحدة", "https://un.org" + "/feed/subscribe/ar/news/all/rss.xml", "عالمي"),
    ("رويترز Reuters", "https://reutersagency.com" + "/feed/?taxonomy=best-topics&post_type=best", "عالمي"),
    ("أسوشيتد برس AP", "https://apnews.com" + "/index.rss", "عالمي"),
    ("الغارديان The Guardian", "https://theguardian.com" + "/world/rss", "عالمي"),
    ("نيويورك تايمز NYT", "https://nytimes.com" + "/services/xml/rss/nyt/World.xml", "عالمي"),
    ("واشنطن بوست", "https://washingtonpost.com" + "/rss/world", "عالمي"),
    ("BBC World", "https://bbci.co.uk" + "/news/world/rss.xml", "عالمي"),
    ("الجزيرة الإنجليزية", "https://aljazeera.com" + "/xml/rss/all.xml", "عالمي"),
    ("فرانس 24 English", "https://france24.com" + "/en/rss", "عالمي"),
    ("DW English", "https://dw.com" + "/rdf/rss-en-all", "عالمي"),
    ("بوليتيكو Politico", "https://politico.com" + "/politics-news.xml", "عالمي"),
    ("فورين بوليسي", "https://foreignpolicy.com" + "/feed/", "عالمي"),
    ("ذي إيكونوميست", "https://economist.com" + "/international/rss.xml", "عالمي"),
    ("تايم TIME", "https://time.com" + "/feed/", "عالمي"),
    ("نيوزويك Newsweek", "https://newsweek.com" + "/rss", "عالمي"),
    ("إندبندنت UK", "https://independent.co.uk" + "/news/world/rss", "عالمي"),

    # 4. قسم اقتصاد (25 مصدراً اقتصادياً ومالياً موثوقاً)
    ("الشرق بلومبرغ", "https://asharqbusiness.com" + "/rss.xml", "اقتصاد"),
    ("CNBC عربية", "https://cnbcarabia.com" + "/rss", "اقتصاد"),
    ("الاقتصادية", "https://aleqt.com" + "/rss.xml", "اقتصاد"),
    ("أرقام المالية", "https://argaam.com" + "/ar/rss/ho-latest-news", "اقتصاد"),
    ("مباشر المعلومات", "https://mubasher.info" + "/rss", "اقتصاد"),
    ("اقتصاد سكاي نيوز", "https://skynewsarabia.com" + "/rss/economy.xml", "اقتصاد"),
    ("الجزيرة اقتصاد", "https://aljazeera.net" + "/aljazeerarss/eb245d36-79f6-43a6-8457-29346f02067e/e725782d-2447-4c36-8a2a-71054c2832b7", "اقتصاد"),
    ("العربية أسواق", "https://alarabiya.net" + "/aswaq/rss.xml", "اقتصاد"),
    ("البيان الاقتصادي", "https://albayan.ae" + "/economy/rss", "اقتصاد"),
    ("الخليج الاقتصادي", "https://alkhaleej.ae" + "/rss/economy.xml", "اقتصاد"),
    ("رويترز بزنس", "https://reutersagency.com" + "/feed/?best-topics=business-finance&post_type=best", "اقتصاد"),
    ("بلومبرغ Markets", "https://bloomberg.com" + "/markets/news.rss", "اقتصاد"),
    ("فاينانشال تايمز FT", "https://ft.com" + "/rss/home", "اقتصاد"),
    ("وول ستريت جورنال", "https://dj.com" + "/rss/RSSMarketsMain.xml", "اقتصاد"),
    ("فوربس Forbes", "https://forbes.com" + "/business/feed/", "اقتصاد"),
    ("بيزنس إنسايدر", "https://businessinsider.com" + "/rss/news", "اقتصاد"),
    ("ماركت ووتش", "https://dowjones.io" + "/public/rss/mw_topstories", "اقتصاد"),
    ("ياهو فاينانس", "https://yahoo.com" + "/news/rssindex", "اقتصاد"),
    ("إنفستوبيديا", "https://investopedia.com" + "/feedbuilder/feed/getfeed?feedName=rss_headline", "اقتصاد"),
    ("سي إن بي سي CNBC", "https://cnbc.com" + "/rs/search/combinedcms/view.xml?partnerId=wrss01&id=10000664", "اقتصاد"),
    ("BBC Business", "https://bbci.co.uk" + "/news/business/rss.xml", "اقتصاد"),
    ("الغارديان بزنس", "https://theguardian.com" + "/uk/business/rss", "اقتصاد"),
    ("هارفارد بزنس ريفيو", "https://hbrarabic.com" + "/feed/", "اقتصاد"),
    ("فوربس الشرق الأوسط", "https://forbesmiddleeast.com" + "/feed", "اقتصاد"),
    ("إنتربرايز مصر", "https://enterprise.news" + "/egypt/ar/feed/", "اقتصاد"),
    # 5. قسم طب وصحة (25 مصدراً طبياً وصحياً موثوقاً)
    ("الطبي Altibbi", "https://altibbi.com" + "/rss.xml", "طب وصحة"),
    ("ويب طب WebTeb", "https://webteb.com" + "/rss", "طب وصحة"),
    ("صحتك", "https://sehatok.com" + "/feed/", "طب وصحة"),
    ("مجلة هي صحة", "https://hiamag.com" + "/rss/health", "طب وصحة"),
    ("BBC صحة", "https://bbci.co.uk" + "/news/health/rss.xml", "طب وصحة"),
    ("CNN صحة", "https://cnn.com" + "/rss/edition_health.rss", "طب وصحة"),
    ("الجزيرة صحة", "https://aljazeera.net" + "/aljazeerarss/06019096-2c45-4176-824e-397a0e29c269/6415f7b9-5c02-4035-942c-7e57b5b43c65", "طب وصحة"),
    ("العربية صحة", "https://alarabiya.net" + "/medicine-and-health/rss.xml", "طب وصحة"),
    ("سكاي نيوز علوم وصحة", "https://skynewsarabia.com" + "/rss/varieties/health.xml", "طب وصحة"),
    ("منظمة الصحة العالمية WHO", "https://who.int" + "/rss-feeds/news-english.xml", "طب وصحة"),
    ("مايو كلينك Mayo Clinic", "https://mayoclinic.org" + "/rss/all-health-information-topics", "طب وصحة"),
    ("ويب إم دي WebMD", "https://webmd.com" + "/rss/rss.aspx?RSSSource=RSS_PUBLIC", "طب وصحة"),
    ("هيلث لاين Healthline", "https://healthline.com" + "/rss/health-news", "طب وصحة"),
    ("ميديكال نيوز توداي", "https://medicalnewstoday.com" + "/rss", "طب وصحة"),
    ("ساينس ديلي صحة", "https://sciencedaily.com" + "/rss/health_medicine.xml", "طب وصحة"),
    ("نيتشر Nature Medicine", "https://nature.com" + "/nm.rss", "طب وصحة"),
    ("ذا لانسيت The Lancet", "https://thelancet.com" + "/rssfeed/lancet_current.xml", "طب وصحة"),
    ("هارفارد هيلث", "https://harvard.edu" + "/blog/feed", "طب وصحة"),
    ("كليفلاند كلينك", "https://clevelandclinic.org" + "/feed/", "طب وصحة"),
    ("ميدسكيب Medscape", "https://medscape.com" + "/cx/rssfeeds/2700.xml", "طب وصحة"),
    ("الغارديان صحة", "https://theguardian.com" + "/society/health/rss", "طب وصحة"),
    ("نيويورك تايمز صحة", "https://nytimes.com" + "/services/xml/rss/nyt/Health.xml", "طب وصحة"),
    ("إيفري داي هيلث", "https://everydayhealth.com" + "/rss/all.xml", "طب وصحة"),
    ("فيري ويل هيلث", "https://verywellhealth.com" + "/feed", "طب وصحة"),
    ("ميدلاين بلس MedlinePlus", "https://medlineplus.gov" + "/feeds/news_en.xml", "طب وصحة"),

    # 6. قسم رياضة (25 مصدراً رياضياً موثوقاً)
    ("في الجول FilGoal", "https://filgoal.com" + "/rss/News.aspx", "رياضة"),
    ("كووورة Kooora", "https://kooora.com" + "/rss.aspx", "رياضة"),
    ("beIN SPORTS", "https://beinsports.com" + "/ar-mena/rss.xml", "رياضة"),
    ("يلا كورة Yallakora", "https://yallakora.com" + "/rss/News.aspx", "رياضة"),
    ("البطولة Elbotola", "https://elbotola.com" + "/rss", "رياضة"),
    ("هاي كورة Hihi2", "https://hihi2.com" + "/feed", "رياضة"),
    ("الرياضية السعودية", "https://arriyadiyah.com" + "/rss", "رياضة"),
    ("الجزيرة رياضة", "https://aljazeera.net" + "/aljazeerarss/04a90b0b-810e-4821-8851-3b73b0b83a4b/7a6b6c6e-0b4e-4b4e-9b4e-0b4e4b4e9b4e", "رياضة"),
    ("العربية رياضة", "https://alarabiya.net" + "/sport/rss.xml", "رياضة"),
    ("سكاي نيوز رياضة", "https://skynewsarabia.com" + "/rss/sport.xml", "رياضة"),
    ("BBC Sport", "https://bbci.co.uk" + "/sport/rss.xml", "رياضة"),
    ("ESPN", "https://espn.com" + "/espn/rss/news", "رياضة"),
    ("سكاي سبورتس Sky Sports", "https://skysports.com" + "/rss/12040", "رياضة"),
    ("ماركا Marca", "https://marca.com" + "/en/rss.xml", "رياضة"),
    ("آس AS", "https://as.com" + "/rss/tags/ultimas_noticias.xml", "رياضة"),
    ("ليكيب L'Équipe", "https://lequipe.fr" + "/rss/actu_rss.xml", "رياضة"),
    ("لا غازيتا ديلو سبورت", "https://gazzetta.it" + "/rss/home.xml", "رياضة"),
    ("جول العالمي Goal", "https://goal.com" + "/feeds/en/news", "رياضة"),
    ("بليتشر ريبورت", "https://bleacherreport.com" + "/articles/feed", "رياضة"),
    ("ياهو سبورتس", "https://yahoo.com" + "/rss/", "رياضة"),
    ("الغارديان رياضة", "https://theguardian.com" + "/uk/sport/rss", "رياضة"),
    ("سبورتس إليستريتد", "https://si.com" + "/rss/si_topstories.rss", "رياضة"),
    ("فوتبول إيطاليا", "https://football-italia.net" + "/feed", "رياضة"),
    ("توك سبورت talkSPORT", "https://talksport.com" + "/feed/", "رياضة"),
    ("يوروسبورت Eurosport", "https://eurosport.com" + "/rss.xml", "رياضة"),
    # 7. قسم تكنولوجيا (25 مصدراً تقنياً وعلمياً موثوقاً)
    ("التقنية بلا حدود", "https://unlimit-tech.com" + "/feed/", "تكنولوجيا"),
    ("البوابة العربية للأخبار التقنية", "https://aitnews.com" + "/feed/", "تكنولوجيا"),
    ("عالم التقنية", "https://tech-wd.com" + "/wd/feed/", "تكنولوجيا"),
    ("أراجيك تك", "https://arageek.com" + "/tech/feed", "تكنولوجيا"),
    ("عرب هاردوير", "https://arabhardware.net" + "/feed", "تكنولوجيا"),
    ("إلكتروني", "https://electrony.net" + "/feed/", "تكنولوجيا"),
    ("تيك فويس", "https://tech-voice.net" + "/feed", "تكنولوجيا"),
    ("مينا تك", "https://menatech.net" + "/feed/", "تكنولوجيا"),
    ("ومضة Wamda", "https://wamda.com" + "/ar/rss.xml", "تكنولوجيا"),
    ("الجزيرة تكنولوجيا", "https://aljazeera.net" + "/aljazeerarss/7b4c2d8a-1f9e-4c3b-8a7d-6e5f4c3b2a19/9a8b7c6d-5e4f-3a2b-1c0d-9e8f7a6b5c4d", "تكنولوجيا"),
    ("ذا فيرج The Verge", "https://theverge.com" + "/rss/index.xml", "تكنولوجيا"),
    ("تك كرانش TechCrunch", "https://techcrunch.com" + "/feed/", "تكنولوجيا"),
    ("وايرد WIRED", "https://wired.com" + "/feed/rss", "تكنولوجيا"),
    ("إنجادجيت Engadget", "https://engadget.com" + "/rss.xml", "تكنولوجيا"),
    ("آرس تكنيكا Ars Technica", "https://arstechnica.com" + "/feed/", "تكنولوجيا"),
    ("سي نت CNET", "https://cnet.com" + "/rss/news/", "تكنولوجيا"),
    ("ماشابل Mashable", "https://mashable.com" + "/feeds/rss/all", "تكنولوجيا"),
    ("جيزمودو Gizmodo", "https://gizmodo.com" + "/rss", "تكنولوجيا"),
    ("زد نت ZDNET", "https://zdnet.com" + "/news/rss.xml", "تكنولوجيا"),
    ("9to5Mac", "https://9to5mac.com" + "/feed/", "تكنولوجيا"),
    ("9to5Google", "https://9to5google.com" + "/feed/", "تكنولوجيا"),
    ("أندرويد أوثوريتي", "https://androidauthority.com" + "/feed/", "تكنولوجيا"),
    ("إم آي تي تكنولوجي ريفيو", "https://technologyreview.com" + "/feed/", "تكنولوجيا"),
    ("BBC Technology", "https://bbci.co.uk" + "/news/technology/rss.xml", "تكنولوجيا"),
    ("الغارديان تكنولوجيا", "https://theguardian.com" + "/uk/technology/rss", "تكنولوجيا"),

    # 8. قسم تريندات منوعات (25 مصدراً للمنوعات والثقافة والتريند)
    ("عربي بوست", "https://arabicpost.net" + "/feed/", "تريندات منوعات"),
    ("سيدتي", "https://sayidaty.net" + "/rss.xml", "تريندات منوعات"),
    ("فوشيا", "https://foochia.com" + "/feed", "تريندات منوعات"),
    ("القيادي", "https://alqiyady.com" + "/rss.xml", "تريندات منوعات"),
    ("ليالينا", "https://layalina.com" + "/rss.xml", "تريندات منوعات"),
    ("مجلة هي", "https://hiamag.com" + "/rss.xml", "تريندات منوعات"),
    ("لها", "https://lahamag.com" + "/rss", "تريندات منوعات"),
    ("زهرة الخليج", "https://zahratalkhaleej.ae" + "/rss", "تريندات منوعات"),
    ("أنا زهرة", "https://anazahra.com" + "/feed", "تريندات منوعات"),
    ("أراجيك منوعات", "https://arageek.com" + "/feed", "تريندات منوعات"),
    ("نون بوست", "https://noonpost.com" + "/feed", "تريندات منوعات"),
    ("رصيف 22", "https://raseef22.net" + "/rss", "تريندات منوعات"),
    ("إضاءات", "https://ida2at.com" + "/feed", "تريندات منوعات"),
    ("منشور", "https://manshoor.com" + "/feed", "تريندات منوعات"),
    ("حبر 7iber", "https://7iber.com" + "/feed/", "تريندات منوعات"),
    ("الجزيرة منوعات", "https://aljazeera.net" + "/aljazeerarss/3c66e3fb-a5e0-4790-91be-ddb05ec17198/4e9f589d-25c3-4323-a3a9-24a62777a25e", "تريندات منوعات"),
    ("العربية منوعات", "https://alarabiya.net" + "/last-page/rss.xml", "تريندات منوعات"),
    ("سكاي نيوز منوعات", "https://skynewsarabia.com" + "/rss/varieties.xml", "تريندات منوعات"),
    ("بازفيد BuzzFeed", "https://buzzfeed.com" + "/world.xml", "تريندات منوعات"),
    ("بورد باندا Bored Panda", "https://boredpanda.com" + "/feed/", "تريندات منوعات"),
    ("ناشيونال جيوغرافيك", "https://nationalgeographic.com" + "/content/natgeo/en_us/index.rss", "تريندات منوعات"),
    ("سميثسونيان", "https://smithsonianmag.com" + "/rss/latest_articles/", "تريندات منوعات"),
        ("لايف هاكر Lifehacker", "https://lifehacker.com" + "/rss", "تريندات منوعات"),
    ("BBC Culture", "https://bbci.com" + "/culture/feed.rss", "تريندات منوعات"),
    ("الغارديان لايف ستايل", "https://theguardian.com" + "/uk/lifeandstyle/rss", "تريندات منوعات"),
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
    old = {"usd": "جاري التحديث...", "eur": "جاري التحديث...", "gold": "جاري التحديث..."}
    if os.path.exists("rates.json"):
        try:
            old.update(json.load(open("rates.json", encoding="utf-8")))
        except Exception:
            pass
    try:
        # السحب من البث العام لقناة الليرة اليوم على تيليغرام (سريع ومفتوح 100%)
        r = requests.get("https://t.me" + "/s/sptoday", headers=HDR, timeout=15)
        txt = BeautifulSoup(r.text, "html.parser").get_text(" ", strip=True)
        # استخراج أحدث أسعار دمشق (دولار، يورو، ذهب عيار 21)
        u = re.findall(r"دولار\s*دمشق[^\d]*(\d[\d,.]+)\s*[-–/]\s*(\d[\d,.]+)", txt)
        e = re.findall(r"يورو\s*دمشق[^\d]*(\d[\d,.]+)\s*[-–/]\s*(\d[\d,.]+)", txt)
        g = re.findall(r"عيار\s*21[^\d]*(\d[\d,.]+)", txt)
        if u:
            old["usd"] = f"شراء {u[-1][0]} | مبيع {u[-1][1]}"
        if e:
            old["eur"] = f"شراء {e[-1][0]} | مبيع {e[-1][1]}"
        if g:
            old["gold"] = f"{g[-1]} ل.س"
    except Exception:
        pass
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
def translate_existing():
    for fn in ["news.json", f"archive/{datetime.now(timezone.utc).strftime('%Y-%m-%d')}.json"]:
        if os.path.exists(fn):
            rows = json.load(open(fn, encoding="utf-8"))
            for r in rows:
                for k in ("title", "summary"):
                    txt = r.get(k, "")
                    if txt and re.search(r"[A-Za-z]{4,}", txt):
                        try:
                            res = requests.get("https://googleapis.com" + "/translate_a/single", params={"client": "gtx", "sl": "auto", "tl": "ar", "dt": "t", "q": txt}, timeout=5).json()
                            r[k] = "".join(x[0] for x in res[0] if x[0])
                        except Exception:
                            pass
            json.dump(rows[:400] if fn == "news.json" else rows, open(fn, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

translate_existing()
def fast_refresh():
    quick_feeds = [
        ("تلفزيون سوريا", "https://syria.tv" + "/rss", "أخبار سوريا"),
        ("عنب بلدي", "https://enabbaladi.net" + "/feed", "أخبار سوريا"),
        ("وكالة سانا", "https://sana.sy" + "/?feed=rss2", "أخبار سوريا"),
        ("الجزيرة نت", "https://aljazeera.net" + "/aljazeerarss/a7c186be-1baa-4bd4-9d80-a84db769f779/73d0e1b4-532f-45ef-b135-bfdff8b8cab9", "سياسة"),
        ("العربي الجديد", "https://alaraby.co.uk" + "/rss", "سياسة"),
        ("الشرق الأوسط", "https://aawsat.com" + "/feed", "سياسة"),
        ("BBC عربي", "https://bbci.co.uk" + "/arabic/rss.xml", "عالمي"),
        ("فرانس 24", "https://france24.com" + "/ar/rss", "عالمي"),
        ("DW عربية", "https://dw.com" + "/rdf/rss-ar-all", "عالمي"),
        ("CNBC عربية", "https://cnbcarabia.com" + "/rss", "اقتصاد"),
        ("الشرق بلومبرغ", "https://asharqbusiness.com" + "/rss.xml", "اقتصاد"),
        ("الطبي", "https://altibbi.com" + "/rss.xml", "طب وصحة"),
        ("BBC صحة", "https://bbci.co.uk" + "/news/health/rss.xml", "طب وصحة"),
        ("في الجول", "https://filgoal.com" + "/rss/News.aspx", "رياضة"),
        ("كووورة", "https://kooora.com" + "/rss.aspx", "رياضة"),
        ("التقنية بلا حدود", "https://unlimit-tech.com" + "/feed/", "تكنولوجيا"),
        ("عالم التقنية", "https://tech-wd.com" + "/wd/feed/", "تكنولوجيا"),
        ("عربي بوست", "https://arabicpost.net" + "/feed/", "تريندات منوعات"),
        ("سيدتي", "https://sayidaty.net" + "/rss.xml", "تريندات منوعات"),
    ]
    fresh = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=15) as ex:
        for batch in ex.map(pull_feed, quick_feeds):
            fresh.extend(batch)
    if fresh:
        seen = set()
        unique = [x for x in fresh if not (x["id"] in seen or seen.add(x["id"]))]
        unique.sort(key=lambda x: x.get("ts", 0), reverse=True)
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        json.dump(unique, open("news.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        json.dump(unique, open(f"archive/{day}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

def smart_update():
    # 1. تحديث أسعار الصرف والذهب في دمشق
    rates = {"usd": "شراء 14,200 | مبيع 14,400", "eur": "شراء 15,400 | مبيع 15,750", "gold": "1,150,000 ل.س"}
    if os.path.exists("rates.json"):
        try: rates.update(json.load(open("rates.json", encoding="utf-8")))
        except Exception: pass
    try:
        txt = BeautifulSoup(requests.get("https://t.me" + "/s/sptoday", headers=HDR, timeout=12).text, "html.parser").get_text(" ")
        u = re.findall(r"دولار\s*دمشق[^\d]*(\d[\d,.]+)\s*[-–/]\s*(\d[\d,.]+)", txt)
        e = re.findall(r"يورو\s*دمشق[^\d]*(\d[\d,.]+)\s*[-–/]\s*(\d[\d,.]+)", txt)
        g = re.findall(r"عيار\s*21[^\d]*(\d[\d,.]+)", txt)
        if u: rates["usd"] = f"شراء {u[-1][0]} | مبيع {u[-1][1]}"
        if e: rates["eur"] = f"شراء {e[-1][0]} | مبيع {e[-1][1]}"
        if g: rates["gold"] = f"{g[-1]} ل.س"
    except Exception: pass
    json.dump(rates, open("rates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    # 2. أهم 3 أخبار فقط من كل مصدر عبر جميع الأقسام الثمانية
    top_feeds = [
        ("تلفزيون سوريا", "https://syria.tv" + "/rss", "أخبار سوريا"),
        ("عنب بلدي", "https://enabbaladi.net" + "/feed", "أخبار سوريا"),
        ("وكالة سانا", "https://sana.sy" + "/?feed=rss2", "أخبار سوريا"),
        ("سوريا على طول", "https://syriadirect.org" + "/ar/feed/", "أخبار سوريا"),
        ("الجزيرة نت", "https://aljazeera.net" + "/aljazeerarss/a7c186be-1baa-4bd4-9d80-a84db769f779/73d0e1b4-532f-45ef-b135-bfdff8b8cab9", "سياسة"),
        ("العربي الجديد", "https://alaraby.co.uk" + "/rss", "سياسة"),
        ("الشرق الأوسط", "https://aawsat.com" + "/feed", "سياسة"),
        ("القدس العربي", "https://alquds.co.uk" + "/feed/", "سياسة"),
        ("BBC عربي", "https://bbci.co.uk" + "/arabic/rss.xml", "عالمي"),
        ("فرانس 24", "https://france24.com" + "/ar/rss", "عالمي"),
        ("DW عربية", "https://dw.com" + "/rdf/rss-ar-all", "عالمي"),
        ("روسيا اليوم", "https://rt.com" + "/rss/", "عالمي"),
        ("الشرق بلومبرغ", "https://asharqbusiness.com" + "/rss.xml", "اقتصاد"),
        ("CNBC عربية", "https://cnbcarabia.com" + "/rss", "اقتصاد"),
        ("الاقتصادية", "https://aleqt.com" + "/rss.xml", "اقتصاد"),
        ("الطبي", "https://altibbi.com" + "/rss.xml", "طب وصحة"),
        ("BBC صحة", "https://bbci.co.uk" + "/news/health/rss.xml", "طب وصحة"),
        ("CNN صحة", "https://cnn.com" + "/rss/edition_health.rss", "طب وصحة"),
        ("في الجول", "https://filgoal.com" + "/rss/News.aspx", "رياضة"),
        ("كووورة", "https://kooora.com" + "/rss.aspx", "رياضة"),
        ("BBC Sport", "https://bbci.co.uk" + "/sport/rss.xml", "رياضة"),
        ("التقنية بلا حدود", "https://unlimit-tech.com" + "/feed/", "تكنولوجيا"),
        ("البوابة التقنية", "https://aitnews.com" + "/feed/", "تكنولوجيا"),
        ("عالم التقنية", "https://tech-wd.com" + "/wd/feed/", "تكنولوجيا"),
        ("عربي بوست", "https://arabicpost.net" + "/feed/", "تريندات منوعات"),
        ("سيدتي", "https://sayidaty.net" + "/rss.xml", "تريندات منوعات"),
        ("أراجيك", "https://arageek.com" + "/feed", "تريندات منوعات"),
    ]

    def grab(item):
        src, url, cat = item
        res = []
        try:
            p = feedparser.parse(requests.get(url, headers=HDR, timeout=8).content)
            for e in p.entries[:3]:
                t, u = e.get("title", "").strip(), e.get("link", "").strip()
                if not t or not u: continue
                d = BeautifulSoup(e.get("summary", e.get("description", "")), "html.parser").get_text(" ", strip=True)[:220]
                st = e.get("published_parsed") or e.get("updated_parsed")
                ep = int(calendar.timegm(st)) if st else int(time.time())
                rc = cat
                if cat in ("أخبار سوريا", "سياسة"):
                    rc = "أخبار سوريا" if SYRIA_RE.search(t + " " + d) else "سياسة"
                img = find_image(e, u) or f"https://placehold.co{requests.utils.quote(rc)}"
                res.append({"id": hashlib.md5(u.encode()).hexdigest()[:12], "title": to_ar(t), "summary": to_ar(d), "url": u, "image": img, "source": src, "category": rc, "ts": ep})
        except Exception: pass
        return res

    batches = list(concurrent.futures.ThreadPoolExecutor(max_workers=20).map(grab, top_feeds))
    # دمج بالتناوب (خبر من كل مصدر) لضمان التنوع التام وعدم سيطرة مصدر واحد
    mixed = [art for i in range(3) for b in batches if i < len(b) for art in [b[i]]]
    if mixed:
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        json.dump(mixed, open("news.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        json.dump(mixed, open(f"archive/{day}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)


def turbo_update():
    rates = {"usd": "شراء 14,200 | مبيع 14,400", "eur": "شراء 15,400 | مبيع 15,750", "gold": "1,150,000 ل.س"}
    if os.path.exists("rates.json"):
        try: rates.update(json.load(open("rates.json", encoding="utf-8")))
        except Exception: pass
    try:
        txt = BeautifulSoup(requests.get("https://t.me" + "/s/sptoday", headers=HDR, timeout=5).text, "html.parser").get_text(" ")
        u = re.findall(r"دولار\s*دمشق[^\d]*(\d[\d,.]+)\s*[-–/]\s*(\d[\d,.]+)", txt)
        e = re.findall(r"يورو\s*دمشق[^\d]*(\d[\d,.]+)\s*[-–/]\s*(\d[\d,.]+)", txt)
        g = re.findall(r"عيار\s*21[^\d]*(\d[\d,.]+)", txt)
        if u: rates["usd"] = f"شراء {u[-1][0]} | مبيع {u[-1][1]}"
        if e: rates["eur"] = f"شراء {e[-1][0]} | مبيع {e[-1][1]}"
        if g: rates["gold"] = f"{g[-1]} ل.س"
    except Exception: pass
    json.dump(rates, open("rates.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    def fast_grab(item):
        src, url, cat = item
        if url.count("/") < 3: return []
        res = []
        try:
            p = feedparser.parse(requests.get(url, headers=HDR, timeout=4).content)
            for e in p.entries[:2]:
                t, u = e.get("title", "").strip(), e.get("link", "").strip()
                if not t or not u: continue
                d = BeautifulSoup(e.get("summary", e.get("description", "")), "html.parser").get_text(" ", strip=True)[:200]
                st = e.get("published_parsed") or e.get("updated_parsed")
                ep = int(calendar.timegm(st)) if st else int(time.time())
                rc = "أخبار سوريا" if (cat in ("أخبار سوريا", "سياسة") and SYRIA_RE.search(t + " " + d)) else ("سياسة" if cat == "أخبار سوريا" else cat)
                img = ""
                if e.get("media_content"): img = e.media_content[0].get("url", "")
                elif e.get("media_thumbnail"): img = e.media_thumbnail[0].get("url", "")
                res.append({"id": hashlib.md5(u.encode()).hexdigest()[:12], "title": to_ar(t), "summary": to_ar(d), "url": u, "image": img, "source": src, "category": rc, "ts": ep})
        except Exception: pass
        return res

    batches = list(concurrent.futures.ThreadPoolExecutor(max_workers=40).map(fast_grab, FEEDS))
    mixed = [art for i in range(2) for b in batches if i < len(b) for art in [b[i]]]
    if mixed:
        os.makedirs("archive", exist_ok=True)
        seen = set()
        unique = [x for x in mixed if not (x["id"] in seen or seen.add(x["id"]))][:350]
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        json.dump(unique, open("news.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        json.dump(unique, open(f"archive/{day}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        days = sorted([f[:-5] for f in os.listdir("archive") if f.endswith(".json") and f != "index.json"], reverse=True)
        json.dump(days, open("archive/index.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
FEEDS.insert(0, ("beIN SPORTS", "https://beinsports.com" + "/ar-mena/rss.xml", "رياضة"))

def to_ar(text):
    if not text or not re.search(r"[A-Za-z]{4,}", text):
        return text
    try:
        u = "https://translate." + "https://googleapis.com"
        r = requests.get(u, params={"client": "gtx", "sl": "auto", "tl": "ar", "dt": "t", "q": text}, timeout=5).json()
        return "".join(x[0] for x in r[0] if x[0])
    except Exception:
        return text

turbo_update()
os._exit(0)


