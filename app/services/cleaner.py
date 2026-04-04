from __future__ import annotations

import re
from collections.abc import Iterable

from app.models import QueryRecord

SPACE_RE = re.compile(r"\s+")


class QueryCleaner:
    def clean(
        self,
        rows: Iterable[QueryRecord],
        stop_words: set[str],
        minus_phrases: set[str],
    ) -> list[QueryRecord]:
        unique: dict[tuple[str, str, int | None, str], QueryRecord] = {}

        for row in rows:
            normalized = self._normalize_phrase(row.source_phrase)
            row.normalized_phrase = normalized
            row.minus_flag = self._contains_any(normalized, stop_words | minus_phrases)
            key = (row.seed_phrase, normalized, row.region_id, row.device)
            prev = unique.get(key)
            if prev is None or prev.impressions < row.impressions:
                unique[key] = row

        return list(unique.values())

    @staticmethod
    def _normalize_phrase(phrase: str) -> str:
        lowered = phrase.lower().strip()
        cleaned = SPACE_RE.sub(" ", lowered)
        return cleaned

    @staticmethod
    def _contains_any(phrase: str, lexicon: set[str]) -> bool:
        tokens = phrase.split()
        return any(token in lexicon for token in tokens)
