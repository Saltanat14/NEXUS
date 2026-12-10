import csv
import hashlib
import json
import os

import feedparser
import requests
import time
CACHE = "data/news_cache.json"

FEEDS = [
    {"name": "GoogleNews: золото", "url": "https://news.google.com/rss/search?q=цена+золота+мировой+рынок&hl=ru&gl=KG&ceid=KG:ru"},
    {"name": "GoogleNews: горная отрасль КР", "url": "https://news.google.com/rss/search?q=Кыргызстан+месторождение+недра+лицензия&hl=ru&gl=KG&ceid=KG:ru"},
    {"name": "GoogleNews: Кумтор", "url": "https://news.google.com/rss/search?q=Кумтор+Кыргызалтын&hl=ru&gl=KG&ceid=KG:ru"},
    {"name": "GoogleNews: перевалы", "url": "https://news.google.com/rss/search?q=перевал+Кыргызстан+закрыт+снегопад&hl=ru&gl=KG&ceid=KG:ru"},
    {"name": "GoogleNews: электроэнергия", "url": "https://news.google.com/rss/search?q=Кыргызстан+электроэнергия+тарифы+отключения&hl=ru&gl=KG&ceid=KG:ru"},
    {"name": "GoogleNews: природные риски", "url": "https://news.google.com/rss/search?q=землетрясение+сель+Кыргызстан&hl=ru&gl=KG&ceid=KG:ru"},
    {"name": "GoogleNews: курс", "url": "https://news.google.com/rss/search?q=Нацбанк+Кыргызстана+курс+доллара&hl=ru&gl=KG&ceid=KG:ru"},
    {"name": "GoogleNews: санкции и пошлины", "url": "https://news.google.com/rss/search?q=Кыргызстан+пошлины+санкции+ЕАЭС&hl=ru&gl=KG&ceid=KG:ru"},
]



REFRESH_MINUTES = 15


def load_rss(url, source_name, timeout=10, retries=2):
    feed = None
    for attempt in range(retries + 1):
        try:
            r = requests.get(url, timeout=timeout, headers={"User-Agent": "Mozilla/5.0"})
            if r.status_code == 429:
                time.sleep(5 * (attempt + 1))
                continue
            r.raise_for_status()
            feed = feedparser.parse(r.content)
            break
        except Exception:
            time.sleep(2)
    if feed is None:
        print(f"[!] {source_name}: недоступен, работаем по кэшу")
        return []

    items = []
    for e in feed.entries:
        title = e.get("title", "").strip()
        real_source = source_name
        if " - " in title:
            title, real_source = title.rsplit(" - ", 1)
        items.append({
            "title": title.strip(),
            "text": "",
            "source": real_source.strip(),
            "date": e.get("published", ""),
            "url": e.get("link", ""),
        })
    return items

def news_id(n):
    return hashlib.md5((n.get("url") or n["title"]).encode("utf-8")).hexdigest()

def collect_all():
    cache = {}
    if os.path.exists(CACHE):
        try:
            cache = json.load(open(CACHE, encoding="utf-8"))
        except Exception:
            cache = {}
        age_min = (time.time() - os.path.getmtime(CACHE)) / 60
        if cache and age_min < REFRESH_MINUTES:
            print(f"Кэш свежий ({age_min:.0f} мин), сеть не используем. Новостей: {len(cache)}")
            return list(cache.values())

    new = 0
    for f in FEEDS:
        for n in load_rss(f["url"], f["name"]) or []:
            i = news_id(n)
            if i not in cache:
                cache[i] = n
                new += 1
        time.sleep(1.5)
    json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"Новых новостей: {new}, всего в кэше: {len(cache)}")
    return list(cache.values())


def load_csv(path):
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def get_news():
    news = collect_all()
    return news if news else load_csv("data/demo_news.csv")
