from core.departments import departments_for
from core.relevance import relevance, tokens
from core.tone import tone


CATEGORIES = {
    "economic":  {"золот": 3, "курс": 3, "доллар": 3, "тариф": 3, "пошлин": 3,
                  "налог": 3, "ставк": 3, "дизел": 3, "топлив": 3, "инфляц": 2,
                  "экспорт": 2, "цена$": 2, "цены$": 2, "цену$": 2},
    "political": {"лицензи": 4, "недр": 3, "поправк": 3, "санкци": 4, "запрет": 3,
                  "регулиров": 3, "правительств": 2, "министерств": 2, "закон$": 3,
                  "закона$": 3, "законы$": 3},
    "social":    {"забастовк": 4, "протест": 4, "профсоюз": 3, "жител": 3,
                  "зарплат": 3, "вахт": 3, "миграц": 2},
    "tech":      {"перевал": 4, "отключен": 4, "кибератак": 4, "хакер": 4,
                  "электроэнерг": 3, "оборудован": 3, "запчаст": 3, "дорог": 3,
                  "технолог": 3, "связь$": 2},
    "natural":   {"землетряс": 5, "сель$": 4, "сели$": 4, "селев": 4, "оползн": 4,
                  "паводок": 4, "снегопад": 4, "лавин": 4, "маловод": 4,
                  "мороз": 3, "засух": 3, "эпидеми": 4, "штормов": 4},
}

STRONG = ["резк", "рекорд", "максимум", "обвал", "скачок", "рухн", "взлет", "критическ"]
WEAK = ["немного", "незначительн", "слегка", "консолид", "стабильн"]


def _match(token, stem):
    return token == stem[:-1] if stem.endswith("$") else token.startswith(stem)


def category_scores(toks):
    scores, why = {}, []
    for cat, d in CATEGORIES.items():
        best, hit = 0, ""
        for t in toks:
            for stem, s in d.items():
                if _match(t, stem) and s > best:
                    best, hit = s, t
        scores[cat] = best
        if best:
            why.append(f"категория {cat} = {best} (слово «{hit}»)")
    return scores, why


def score_event(news):
    title, text = news["title"], news.get("text", "")
    R, rinfo = relevance(title, text)
    empty = {k: 0 for k in CATEGORIES}
    if R < 0.3:
        return {"relevance": R, "tone": 0, "categories": empty, "strength": 0,
                "impact": 0.0, "departments": [], "needs_check": False,
                "explanation": ["не касается компании"]}

    P, conf, hits = tone(title, text)
    toks = tokens(title + " " + title + " " + text)
    cats, why = category_scores(toks)
    S = max(cats.values())

    if S > 0 and any(t.startswith(w) for t in toks for w in STRONG):
        S = min(5, S + 1)
        why.append("сила +1 (слово усиления)")
    if S > 0 and any(t.startswith(w) for t in toks for w in WEAK):
        S = max(1, S - 1)
        why.append("сила -1 (слово ослабления)")

    if S > 2 and rinfo["G"] < 1.0 and not rinfo["ключевой_фактор"]:
        S = 2
        why.append("сила ограничена 2: касается отрасли в целом, не региона компании")

    if any(t.startswith("перевал") for t in toks):
        closed = any(t.startswith("закры") for t in toks)
        reopened = any(t.startswith(w) for t in toks for w in ("открыт", "возобнов", "восстановлен"))
        limited = any(t.startswith("огранич") for t in toks)
        if reopened and not closed:
            S = min(S, 2)
            why.append("сила ограничена 2: перевал открыт, риск снят")
        elif limited and not closed:
            S = min(S, 3)
            why.append("сила ограничена 3: ограничение движения, не закрытие")

    impact = round(P * S * R, 2)

    explanation = [f"релевантность {R} (G={rinfo['G']}, B={rinfo['B']})"]
    explanation += [h[2] for h in hits]
    explanation += why
    return {"relevance": R, "tone": P, "categories": cats, "strength": S,
            "impact": impact, "departments": departments_for(title, text, impact),
            "needs_check": conf < 0.5, "explanation": explanation}


if __name__ == "__main__":
    for t in ["Перевал в Таласской области закрыт из-за снегопада",
              "Цена золота обновила максимум",
              "В Кыргызстане лицензию на месторождение отозвали",
              "Золото немного выросло в преддверии решения ФРС",
              "НЭСК не будет повышать тарифы",
              "Футбольная сборная выиграла матч"]:
        print(t)
        print(score_event({"title": t}), "\n")
