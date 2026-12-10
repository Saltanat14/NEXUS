import re

window = 3
negation = {"не", "нет", "без", "опроверг", "опровергли", "вряд", "отсутствует"}

objects = {
    "золот": +1, "серебр": +1,
    "тариф": -1, "пошлин": -1, "налог": -1, "дизел": -1, "топлив": -1,
    "бензин": -1, "электроэнерг": -1, "инфляц": -1, "ставк": -1, "зарплат": -1,
    "доллар": 0,
}
up = ["рост", "вырос", "выросл", "повыс", "повыш", "подорож", "подорожан", "увелич",
      "поднял", "поднят", "максимум", "взлет", "ускорил"]
down = ["снижен", "сниз", "упал", "подешев", "сократ", "обвал",
        "отмен", "снят", "смягч", "минимум"]

fixed_negation = ["закрыт", "закрыл", "землетряс", "сель$", "сели$", "селев", "оползн",
             "паводок", "отключен", "авари", "забастовк", "протест", "кибератак",
             "хакер", "санкци", "запрет", "лавин", "обрушен", "блокир", "снегопад",
             "штормов", "отозв", "приостанов", "аннулир", "лиши", "дефицит"]
fixed_pos = ["продлен", "возобнов", "восстановлен", "разблокир", "инвестици", "внедрен"]


def tokens(text):
    return re.findall(r"[а-яёa-z0-9]+", text.lower())


def _match(token, stem):
    return token == stem[:-1] if stem.endswith("$") else token.startswith(stem)


def find(toks, stems):
    return [i for i, t in enumerate(toks) if any(_match(t, s) for s in stems)]


def negated(toks, i):
    left = toks[max(0, i - window):i]
    return any(w in negation for w in left)


def tone(title, text=""):
    hits = {}
    for part in (title, text):
        toks = tokens(part)
        ups, downs = find(toks, up), find(toks, down)

        for obj, pol in objects.items():
            for oi in find(toks, [obj]):
                for di in ups + downs:
                    if abs(di - oi) <= 4:
                        direction = +1 if di in ups else -1
                        if negated(toks, di):
                            d = f"«{toks[oi]}» с отрицанием: знак 0"
                            hits[d] = (0, 1, d)
                        else:
                            d = (f"«{toks[oi]}»: направление {direction:+d} "
                                 f"× полярность {pol:+d}")
                            hits[d] = (direction * pol, 1, d)

        for sign, stems in ((-1, fixed_negation), (+1, fixed_pos)):
            for i in find(toks, stems):
                if negated(toks, i):
                    d = f"«{toks[i]}» с отрицанием: знак 0"
                    hits[d] = (0, 1, d)
                else:
                    d = f"событие «{toks[i]}»: знак {sign:+d}"
                    hits[d] = (sign, 1, d)

    hl = list(hits.values())
    signs = [h[0] for h in hl if h[0] != 0]
    if not signs:
        return (0, 0.6, hl) if hl else (0, 0.3, hl)
    total = sum(signs)
    if abs(total) < len(signs):
        return 0, 0.3, hl + [(0, 0, "конфликт знаков: нужна проверка")]
    return (1 if total > 0 else -1), min(1.0, 0.5 + 0.1 * len(signs)), hl


if __name__ == "__main__":
    for t in ["Цена золота обновила максимум",
              "Дизельное топливо подорожало на 8%",
              "Правительство отменило пошлины на ввоз оборудования",
              "НЭСК не будет повышать тарифы",
              "Перевал Тоо-Ашуу закрыт из-за снегопада"]:
        print(t, "->", tone(t)[:2])
