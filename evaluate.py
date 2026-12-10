import numpy as np
import pandas as pd

from core.scoring import score_event

df = pd.read_csv("data/labeled_news.csv", encoding="utf-8-sig")
df = df.dropna(subset=["rel_true"]).copy()
df["tone_true"] = df["tone_true"].fillna(0)
df["impact_true"] = df["impact_true"].fillna(0)

if df.empty:
    raise SystemExit("В data/labeled_news.csv нет размеченных строк (заполните rel_true, tone_true, impact_true)")

scores = [score_event({"title": t, "text": ""}) for t in df["title"]]
df["rel_pred"] = [1 if s["relevance"] >= 0.3 else 0 for s in scores]
df["tone_pred"] = [s["tone"] for s in scores]
df["impact_pred"] = [s["impact"] for s in scores]


def ranks_corr(a, b):
    if len(a) < 3 or a.nunique() < 2 or b.nunique() < 2:
        return float("nan")
    return float(np.corrcoef(a.rank(), b.rank())[0, 1])


def report(sub, name):
    print(f"\n===== {name}: {len(sub)} новостей =====")
    tp = ((sub.rel_pred == 1) & (sub.rel_true == 1)).sum()
    fp = ((sub.rel_pred == 1) & (sub.rel_true == 0)).sum()
    fn = ((sub.rel_pred == 0) & (sub.rel_true == 1)).sum()
    prec = tp / (tp + fp) if tp + fp else 0
    rec = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0
    print(f"Релевантность: Precision {prec:.2f}  Recall {rec:.2f}  F1 {f1:.2f}")

    rel = sub[sub.rel_true == 1]
    if len(rel):
        acc = (rel.tone_pred == rel.tone_true).mean()
        print(f"Тон (по релевантным): точность {acc:.2f}")
        print(pd.crosstab(rel.tone_true, rel.tone_pred,
                          rownames=["истина"], colnames=["система"]))
        mae = (rel.impact_pred - rel.impact_true).abs().mean()
        same = (np.sign(rel.impact_pred) == np.sign(rel.impact_true)).mean()
        print(f"Влияние: MAE {mae:.2f}   совпадение знака {same:.2f}   "
              f"ранговая корреляция {ranks_corr(rel.impact_pred, rel.impact_true):.2f}")


report(df, "ВСЕ")
for part in ("tune", "holdout"):
    sub = df[df["split"] == part]
    if len(sub):
        report(sub, part)

errors = df[(df.rel_pred != df.rel_true) | (df.tone_pred != df.tone_true)]
print("\n===== ОШИБКИ (для слайда «где система ошибается») =====")
for _, r in errors.iterrows():
    print(f"[{r.split}] {r.title[:90]}\n    истина: рел {int(r.rel_true)}, тон {int(r.tone_true)}, "
          f"влияние {r.impact_true}   система: рел {r.rel_pred}, тон {r.tone_pred}, "
          f"влияние {r.impact_pred}")