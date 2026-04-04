from app.models import QueryRecord
from app.services.cleaner import QueryCleaner


def test_cleaner_deduplicates_and_marks_minus() -> None:
    cleaner = QueryCleaner()
    rows = [
        QueryRecord("seed", "Мойка   фасадов   цена", "", 100, "top", 1, "НН", "all", "mock"),
        QueryRecord("seed", "мойка фасадов цена", "", 200, "top", 1, "НН", "all", "mock"),
        QueryRecord("seed", "мойка фасадов своими руками", "", 50, "related", 1, "НН", "all", "mock"),
    ]

    cleaned = cleaner.clean(rows, {"своими"}, {"вакансия"})

    assert len(cleaned) == 2
    best = [r for r in cleaned if r.normalized_phrase == "мойка фасадов цена"][0]
    assert best.impressions == 200
    minus = [r for r in cleaned if "своими" in r.normalized_phrase][0]
    assert minus.minus_flag is True
