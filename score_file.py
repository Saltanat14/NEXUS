import csv
import sys

from core.scoring import score_event

if len(sys.argv) < 2:
    print("Использование: python score_file.py входной.csv [выходной.csv]")
    sys.exit(1)

src = sys.argv[1]
dst = sys.argv[2] if len(sys.argv) > 2 else "result.csv"

with open(src, encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

with open(dst, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["title", "relevance", "tone", "impact", "categories", "departments", "explanation"])
    for r in rows:
        s = score_event({"title": r.get("title", ""), "text": r.get("text", ""),
                         "source": r.get("source", ""), "date": r.get("date", "")})
        w.writerow([r.get("title", ""), s["relevance"], s["tone"], s["impact"],
                    s["categories"], "; ".join(s["departments"]), " | ".join(s["explanation"])])
print(f"Готово: {len(rows)} новостей, результат в {dst}")