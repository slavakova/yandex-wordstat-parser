from app.models import QueryRecord
from app.services.classifier import QueryClassifier


def test_classifier_assigns_intent_and_priority() -> None:
    classifier = QueryClassifier()
    rows = [
        QueryRecord("seed", "мойка фасадов цена нижний новгород", "мойка фасадов цена нижний новгород", 300, "top", 1, "НН", "all", "mock"),
        QueryRecord("seed", "мойка фасадов своими руками", "мойка фасадов своими руками", 100, "related", 1, "НН", "all", "mock"),
    ]

    result = classifier.classify(rows, "all")

    assert result[0].intent == "geo"
    assert result[0].priority == "high"
    assert result[1].intent == "info"
    assert result[1].recommended_campaign_type == "rsya"
