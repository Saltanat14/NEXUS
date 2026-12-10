import math
from datetime import datetime, timedelta
from email.utils import parsedate_to_datetime

from core.relevance import tokens

SENSITIVITY = 5.0
WINDOW_DAYS = 30
CAT_WEIGHTS = {"economic": 0.30, "tech": 0.20, "natural": 0.20,
               "political": 0.15, "social": 0.15}
HALF_LIFE = {"natural": 3, "economic": 7, "social": 14, "tech": 14, "political": 30}
PRIORITY = ["natural", "political", "economic", "social", "tech"]
SOURCE_Q = {"reuters": 0.9, "bbc": 0.9, "kabar": 0.9, "24.kg": 0.8,
            "akipress": 0.8, "googlenews": 0.6}


def parse_date(value, now):
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value).strip())
    except Exception:
        pass
    try:
        return parsedate_to_datetime(str(value)).replace(tzinfo=None)
    except Exception:
        return now


def source_quality(name):
    n = str(name).lower()
    for key, value in SOURCE_Q.items():
        if key in n:
            return value
    return 0.6


def main_category(cats):
    top = max(cats.values())
    for cat in PRIORITY:
        if cats[cat] == top:
            return cat


def dedup(events):
    kept = []
    for e in sorted(events, key=lambda x: x["_date"]):
        words = {t for t in tokens(e["title"]) if len(t) > 3}
        for other in kept:
            other_words = other["_words"]
            if words and other_words and abs((e["_date"] - other["_date"]).total_seconds()) <= 48 * 3600:
                if len(words & other_words) / len(words | other_words) >= 0.6:
                    other["_n"] += 1
                    break
        else:
            e["_words"], e["_n"] = words, 1
            kept.append(e)
    return kept


def is_closure(title):
    toks = tokens(title)
    return any(t.startswith("перевал") for t in toks) and any(t.startswith("закры") for t in toks)


def is_reopened(event, pool):
    for other in pool:
        toks = tokens(other["title"])
        if other["_date"] > event["_date"] and any(t.startswith("перевал") for t in toks) \
                and any(t.startswith("открыт") or t.startswith("возобнов") for t in toks):
            return True
    return False


def compute_index(events, now=None, sensitivity=None):
    sensitivity = sensitivity or SENSITIVITY
    now = now or datetime.now()
    pool = []
    for e in events:
        if e.get("relevance", 0) < 0.3 or abs(e.get("impact", 0)) < 1:
            continue
        e = dict(e)
        e["_date"] = parse_date(e.get("date"), now)
        age = (now - e["_date"]).total_seconds() / 86400
        if 0 <= age <= WINDOW_DAYS:
            e["_age"] = age
            pool.append(e)

    sums = {cat: 0.0 for cat in CAT_WEIGHTS}
    present, contribs, alerts = set(), [], []

    for e in dedup(pool):
        cats = e["categories"]
        total = sum(cats.values())
        if total == 0:
            continue
        quality = min(1.0, e.get("Q", source_quality(e.get("source", ""))) + 0.05 * (e["_n"] - 1))
        half = HALF_LIFE[main_category(cats)]
        decay = 2 ** (-e["_age"] / half)
        if is_closure(e["title"]) and not is_reopened(e, pool):
            decay = 1.0
        weight = quality * decay
        for cat, score in cats.items():
            if score > 0:
                sums[cat] += weight * e["impact"] * score / total
                present.add(cat)
        contribs.append({"title": e["title"], "impact": e["impact"],
                         "weight": round(weight, 3),
                         "contribution": round(weight * e["impact"], 3),
                         "age_days": round(e["_age"], 1), "event": e})
        if e["impact"] <= -4 and decay >= 0.5:
            alerts.append(e["title"])

    cat_index = {cat: round(5 * math.tanh(sums[cat] / sensitivity), 2) for cat in present}
    wsum = sum(CAT_WEIGHTS[cat] for cat in present)
    index = sum(CAT_WEIGHTS[cat] * cat_index[cat] for cat in present) / wsum if wsum else 0.0
    if alerts:
        index = min(index, 0.0)

    contribs.sort(key=lambda c: abs(c["contribution"]), reverse=True)
    return {"index": round(index, 2), "categories": cat_index,
            "completeness": f"{len(present)}/5 категорий с данными",
            "alerts": alerts, "contributions": contribs}


if __name__ == "__main__":
    now = datetime(2026, 12, 10, 12, 0)

    def ago(d):
        return (now - timedelta(days=d)).isoformat()

    demo = [
        {"title": "Перевал закрыт (демо)", "impact": -3.6, "relevance": 0.9, "Q": 0.8,
         "date": ago(1), "categories": {"economic": 1, "political": 0, "social": 0, "tech": 4, "natural": 4}},
        {"title": "Золото максимум (демо)", "impact": 3.2, "relevance": 0.8, "Q": 0.9,
         "date": ago(2), "categories": {"economic": 4, "political": 0, "social": 0, "tech": 0, "natural": 0}},
        {"title": "Поправки в закон о недрах (демо)", "impact": -2.4, "relevance": 0.8, "Q": 0.9,
         "date": ago(5), "categories": {"economic": 1, "political": 3, "social": 0, "tech": 0, "natural": 0}},
    ]
    r = compute_index(demo, now, sensitivity=3.0)
    print("Индекс при K=3:", r["index"], "(ожидаем около -0.29; в демо перевал закрыт — затухание отключено)")
    print(r["categories"], r["completeness"])
