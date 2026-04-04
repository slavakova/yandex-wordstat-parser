from __future__ import annotations

from urllib.parse import quote_plus

from app.models import QueryRecord


class QueryClusterizer:
    def clusterize(self, rows: list[QueryRecord], domain: str | None) -> list[QueryRecord]:
        for row in rows:
            row.cluster = self._cluster_name(row)
            row.recommended_ad_group = row.cluster
            row.recommended_landing = self._landing_url(domain, row)
        return rows

    @staticmethod
    def _cluster_name(row: QueryRecord) -> str:
        tokens = row.normalized_phrase.split()
        head = " ".join(tokens[:2]) if len(tokens) >= 2 else row.normalized_phrase
        return f"{row.intent}:{head}".strip(":")

    @staticmethod
    def _landing_url(domain: str | None, row: QueryRecord) -> str:
        if not domain:
            return ""
        slug = quote_plus(row.seed_phrase.replace(" ", "-"))
        if row.intent == "info":
            return f"https://{domain}/blog/{slug}"
        return f"https://{domain}/services/{slug}"
