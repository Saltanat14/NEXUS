import csv
import json
import random

random.seed(42)
cache = json.load(open("data/news_cache.json", encoding="utf-8"))

seen, unique = set(), []
for n in cache.values():
    title = n["title"].strip()
    key = title.lower()[:40]
    if not title or key in seen:
        continue
    seen.add(key)
    unique.append({"title": title, "source": n.get("source", "")})
random.shuffle(unique)
rows = unique[:50]


EDGE = [
    "Правительство отменило пошлины на ввоз горного оборудования",
    "Перевал Тоо-Ашуу закрыт из-за схода лавины",
    "В Таласской области зафиксировано землетрясение магнитудой 5",
    "Нацбанк повысил учётную ставку",
    "Дизельное топливо подорожало на 10%",
    "Минэнерго не будет повышать тарифы на электроэнергию в этом году",
    "Хакеры атаковали промышленные компании региона",
    "Профсоюз горняков обсуждает условия труда в отрасли",
    "Сборная Кыргызстана по футболу выиграла матч",
    "В Бишкеке открылся новый ресторан",
    "Жители села обратились к компании с предложением по ремонту дороги",
    "В регионе открыт новый колледж горного дела",
]
rows += [{"title": t, "source": "учебный пример"} for t in EDGE]
random.shuffle(rows)

with open("data/labeled_news.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["split", "title", "source", "rel_true", "tone_true", "impact_true"])
    for i, r in enumerate(rows):
        split = "tune" if i < 0.6 * len(rows) else "holdout"
        w.writerow([split, r["title"], r["source"], "", "", ""])
print("Готово:", len(rows), "новостей в data/labeled_news.csv")