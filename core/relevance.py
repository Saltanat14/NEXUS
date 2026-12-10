import re

geo = {
    "джерой": 1.0, "джеруй": 1.0, "талас": 1.0,
    "кыргызстан": 0.8, "бишкек": 0.8, "кыргыз": 0.8,
    "казахстан": 0.5, "узбекистан": 0.5, "китай": 0.5,
    "еаэс": 0.5, "центральн": 0.5,
    "мировой": 0.3, "глобальн": 0.3,
}

industry = {
    "золот": 1.0, "рудник": 1.0, "недр": 1.0, "добыч": 1.0,
    "месторожден": 1.0, "лицензи": 1.0,
    "электроэнерг": 0.6, "энергетик": 0.6, "перевал": 0.6, "тариф": 0.6,
    "дизел": 0.6, "топлив": 0.6, "доллар": 0.6, "пошлин": 0.6,
    "закуп": 0.6, "поставк": 0.6,
    "экономик": 0.3, "закон": 0.3, "налог": 0.3,
}

key_factors = ["золот", "доллар", "дизел", "тариф", "пошлин", "перевал"]
stop = ["ювелир", "футбол", "матч", "шоу", "концерт", "ресторан"]

regional_events = ["землетряс", "оползн", "паводок", "снегопад", "лавин", "маловод",
                   "заморозк", "штормов", "эпидеми", "вспышк", "кибератак", "хакер",
                   "профсоюз", "забастовк", "отключен", "гэс"]
regional_exact = ["сель", "сели", "селевой", "селевые"]

foreign_markers = ["вьетнам", "донг", "sjc", "btmc", "pnj", "vnd", "индия", "индии", "рупи",
                   "азербайджан", "сингапур", "японии", "таиланд", "филиппин", "турции"]


def tokens(text):
    text = text.lower().replace("золотовалют", "валют")
    return re.findall(r"[а-яёa-z0-9]+", text)


def best_weight(toks, dictionary):
    best = 0.0
    for t in toks:
        for stem, w in dictionary.items():
            if t.startswith(stem):
                best = max(best, w)
    return best


def relevance(title, text=""):
    toks = tokens(title + " " + title + " " + text)
    g = best_weight(toks, geo)
    b = best_weight(toks, industry)

    if any(t.startswith(s) for t in toks for s in stop):
        b = max(0.0, b - 0.5)

    if b < 0.6 and g >= 0.5:
        if any(t.startswith(s) for t in toks for s in regional_events) \
                or any(t in regional_exact for t in toks):
            b = 0.8 if g >= 1.0 else 0.6

    if b == 0:
        return 0.0, {"G": g, "B": b, "ключевой_фактор": False}

    r = 0.4 * g + 0.6 * b
    is_key = any(t.startswith(k) for t in toks for k in key_factors)

    if g < 0.8 and any(t.startswith(m) for t in toks for m in foreign_markers):
        r = min(r, 0.25)
        is_key = False

    if is_key and b >= 0.6:
        r = max(r, 0.8)

    return round(r, 2), {"G": g, "B": b, "ключевой_фактор": is_key}


if __name__ == "__main__":
    for t in ["Цена золота обновила максимум",
              "Перевал в Таласской области закрыт",
              "Футбольная сборная выиграла матч",
              "Ювелирная выставка открылась в Бишкеке",
              "Цены на золото в SJC выросли во Вьетнаме"]:
        print(t, "->", relevance(t))
