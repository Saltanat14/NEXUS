from datetime import datetime, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from data.collectors import get_news
from core.scoring import score_event
from core.index import compute_index

st.set_page_config(page_title="NEXUS", layout="wide")

GOLD = "#E99F10"
RED = "#E22D00"
GREEN = "#2E8B57"

CAT_NAMES = {"economic": "Экономическая", "political": "Политическая",
             "social": "Социальная", "tech": "Технологическая", "natural": "Природная"}


@st.cache_data(ttl=900)
def load_events():
    try:
        news = get_news()
    except Exception:
        news = []
    return [{**n, **score_event(n)} for n in news]


def status(value):
    if value < -3:
        return "Критически неблагоприятная обстановка", RED
    if value < -1:
        return "Неблагоприятная обстановка", RED
    if value <= 1:
        return "Относительно нейтральная обстановка", GOLD
    if value <= 3:
        return "Благоприятная обстановка", GREEN
    return "Очень благоприятная обстановка", GREEN


def level(impact):
    if abs(impact) >= 4:
        return "🔴 Критическое" if impact < 0 else "🟡 Крупная возможность"
    if abs(impact) >= 3:
        return "🟠 Важное" if impact < 0 else "🟢 Возможность"
    return "⚪ Обычное"


st.sidebar.title("NEXUS")
events = load_events()
period = st.sidebar.selectbox("Период графика, дней", [7, 14, 30], index=1)
if st.sidebar.button("Обновить данные"):
    st.cache_data.clear()

st.sidebar.title("NEXUS")
period = st.sidebar.selectbox("Период графика, дней", [7, 14, 30], index=1)
if st.sidebar.button("Обновить данные"):
    st.cache_data.clear()

st.sidebar.markdown("---")
st.sidebar.subheader("Проверить новость")
manual_title = st.sidebar.text_input("Заголовок")
manual_text = st.sidebar.text_area("Текст (необязательно)")
if st.sidebar.button("Оценить") and manual_title:
    s = score_event({"title": manual_title, "text": manual_text,
                     "source": "ручной ввод", "date": ""})
    st.sidebar.metric("Влияние", f"{s['impact']:+.1f}")
    st.sidebar.write(f"Релевантность: {s['relevance']}, тон: {s['tone']}")
    st.sidebar.write("Категории: " + ", ".join(f"{k} {v}" for k, v in s["categories"].items() if v))
    if s["departments"]:
        st.sidebar.write("Подразделения: " + ", ".join(s["departments"]))
    for line in s["explanation"]:
        st.sidebar.write("• " + line)

events = load_events()
events = load_events()
now = datetime.now()
result = compute_index(events, now)
text, color = status(result["index"])


st.title("NEXUS: индекс влияния внешней среды")
c1, c2 = st.columns([1, 2])
with c1:
    st.markdown(f"<div style='font-size:72px;font-weight:700;color:{color}'>"
                f"{result['index']:+.2f}</div>", unsafe_allow_html=True)
    st.markdown(f"**{text}**")
    st.caption(f"Обновлено: {now:%d.%m.%Y %H:%M}. {result['completeness']}. "
               f"Событий в базе: {len(events)}")
with c2:
    if result["alerts"]:
        st.error("ТРЕБУЕТ ВНИМАНИЯ: " + "; ".join(result["alerts"]))
    else:
        st.success("Критических событий сейчас нет")


days, values = [], []
for d in range(period, -1, -1):
    moment = now - timedelta(days=d)
    days.append(moment.date())
    values.append(compute_index(events, moment)["index"])

fig = go.Figure()
fig.add_hrect(y0=-5, y1=-1, fillcolor=RED, opacity=0.07, line_width=0)
fig.add_hrect(y0=1, y1=5, fillcolor=GREEN, opacity=0.07, line_width=0)
fig.add_trace(go.Scatter(x=days, y=values, mode="lines+markers",
                         line=dict(color=GOLD, width=3), name="Индекс"))
fig.update_layout(title="Динамика индекса", yaxis=dict(range=[-5, 5], title="Индекс"),
                  height=320, margin=dict(l=10, r=10, t=40, b=10))
st.plotly_chart(fig, use_container_width=True)

left, right = st.columns(2)
with left:
    st.subheader("Категории риска")
    cat_values = [result["categories"].get(k, 0) for k in CAT_NAMES]
    bar = go.Figure(go.Bar(x=cat_values, y=list(CAT_NAMES.values()), orientation="h",
                           marker_color=[RED if v < 0 else GREEN for v in cat_values]))
    bar.update_layout(xaxis=dict(range=[-5, 5]), height=300,
                      margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(bar, use_container_width=True)
with right:
    st.subheader("Из чего сложился индекс")
    if result["contributions"]:
        table = pd.DataFrame([{"Событие": c["title"], "Влияние": c["impact"],
                               "Вес": c["weight"], "Вклад": c["contribution"],
                               "Дней назад": c["age_days"]}
                              for c in result["contributions"][:8]])
        st.dataframe(table, hide_index=True, use_container_width=True)
    else:
        st.info("Нет событий, которые учитываются в индексе")

st.subheader("Лента событий (по силе влияния)")
feed = [e for e in events if e.get("relevance", 0) >= 0.3]
feed.sort(key=lambda e: abs(e.get("impact", 0)), reverse=True)
unique, seen = [], []

for e in feed:
    words = {w for w in e["title"].lower().split() if len(w) > 3}
    if any(words and s and len(words & s) / len(words | s) >= 0.6 for s in seen):
        continue
    seen.append(words)
    unique.append(e)
feed = unique
if not feed:
    st.info("Релевантных событий пока нет")
for e in feed[:30]:
    title = f"{level(e['impact'])}   {e['impact']:+.1f}   {e['title']}"
    with st.expander(title):
        st.write(f"**Источник:** {e.get('source', '')}   **Дата:** {e.get('date', '')}")
        tone_word = {1: "положительная", 0: "нейтральная", -1: "отрицательная"}[e["tone"]]
        st.write(f"**Тон:** {tone_word}   **Релевантность:** {e['relevance']}   "
                 f"**Сила:** {e['strength']}")
        st.write("**Категории:** " + ", ".join(
            f"{CAT_NAMES[k]} {v}" for k, v in e["categories"].items() if v))
        if e.get("departments"):
            st.write("**Подразделения:** " + ", ".join(e["departments"]))
        if e.get("needs_check"):
            st.warning("Нужна проверка специалиста")
        st.write("**Почему так оценено:**")
        for line in e["explanation"]:
            st.write("• " + line)