from __future__ import annotations

from typing import Literal
from app.models import Priority, QueryRecord


class QueryClassifier:
    HOT_WORDS = {"цена", "стоимость", "заказать", "купить", "под ключ", "услуга"}
    WARM_WORDS = {"отзывы", "расчет", "сколько стоит", "прайс"}
    INFO_WORDS = {"как", "что такое", "своими руками", "инструкция"}
    GEO_WORDS = {"нижний", "новгород", "москва", "спб"}
    COMPETITOR_WORDS = {"avito", "youdo", "профи", "яндекс услуги"}

    def classify(self, rows: list[QueryRecord], mode: Literal["seo", "search", "rsya", "all"]) -> list[QueryRecord]:
        for row in rows:
            text = row.normalized_phrase
            row.intent = self._detect_intent(text)
            row.priority = self._detect_priority(row.intent, row.minus_flag)
            row.recommended_campaign_type = self._campaign_type(row.intent, mode)
            row.notes = "minus phrase candidate" if row.minus_flag else ""
        return rows

    def _detect_intent(self, text: str) -> str:
        if self._match_any(text, self.COMPETITOR_WORDS):
            return "competitor"
        if self._match_any(text, self.INFO_WORDS):
            return "info"
        if self._match_any(text, self.HOT_WORDS) and self._match_any(text, self.GEO_WORDS):
            return "geo"
        if self._match_any(text, self.HOT_WORDS):
            return "commercial_hot"
        if self._match_any(text, self.WARM_WORDS):
            return "commercial_warm"
        if any(word in text for word in ["мойка", "утепление", "ремонт", "спил"]):
            return "service_subtype"
        return "unclear"

    @staticmethod
    def _detect_priority(intent: str, minus_flag: bool) -> Priority:
        if minus_flag:
            return "trash"
        if intent in {"commercial_hot", "geo"}:
            return "high"
        if intent in {"commercial_warm", "service_subtype", "competitor"}:
            return "medium"
        if intent in {"info", "unclear"}:
            return "low"
        return "low"

    @staticmethod
    def _campaign_type(intent: str, mode: Literal["seo", "search", "rsya", "all"]) -> str:
        if mode != "all":
            return mode
        if intent in {"commercial_hot", "geo", "commercial_warm"}:
            return "search"
        if intent in {"info", "unclear"}:
            return "rsya"
        return "seo"

    @staticmethod
    def _match_any(text: str, words: set[str]) -> bool:
        return any(word in text for word in words)
