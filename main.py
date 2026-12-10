# import time
# from data.collectors import get_news
# from core.scoring import score_event
#
# def process(news_list):
#     return [{**n, **score_event(n)} for n in news_list]
#
# if __name__ == "__main__":
#     while True:
#         results = process(get_news())
#         results.sort(key=lambda r: abs(r["impact"]), reverse=True)
#         for r in results[:10]:
#             print(f'{r["impact"]:+.1f}  {r["title"]}')
#         time.sleep(15 * 60)
#


from data.collectors import get_news
from core.scoring import score_event
from core.index import compute_index


def process(news_list):
    return [{**n, **score_event(n)} for n in news_list]


if __name__ == "__main__":
    events = process(get_news())
    result = compute_index(events)

    print(f"ИНДЕКС: {result['index']:+.2f}   ({result['completeness']})")
    print("Категории:", result["categories"])
    if result["alerts"]:
        print("ТРЕБУЕТ ВНИМАНИЯ:", result["alerts"])
    print("\nТоп событий по вкладу:")
    for c in result["contributions"][:10]:
        print(f'{c["impact"]:+.1f}  вес {c["weight"]}  {c["title"]}')