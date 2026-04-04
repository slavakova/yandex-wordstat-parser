from __future__ import annotations

import json
import logging
from dataclasses import asdict
from urllib.error import URLError
from urllib.request import Request, urlopen

from app.config import RuntimeConfig, Settings
from app.models import QueryRecord

logger = logging.getLogger(__name__)


class YandexWordstatClient:
    """Thin API client with configurable endpoint and graceful fallback."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.url = f"{settings.wordstat_base_url.rstrip('/')}/{settings.wordstat_endpoint.lstrip('/')}"

    def fetch_queries(self, runtime: RuntimeConfig) -> list[QueryRecord]:
        if self.settings.wordstat_use_mock or not self.settings.yandex_access_token:
            logger.warning("Wordstat API token is not configured or mock mode enabled. Using mock response.")
            return self._mock_queries(runtime)

        payload = self._build_payload(runtime)
        headers = {
            "Authorization": f"Bearer {self.settings.yandex_access_token}",
            "Client-Login": self.settings.yandex_login,
            "Accept-Language": "ru",
            "Content-Type": "application/json",
        }
        try:
            request = Request(
                self.url,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urlopen(request, timeout=self.settings.wordstat_timeout_seconds) as response:
                body = response.read().decode("utf-8")
                raw = json.loads(body)
            rows = self._parse_response(raw, runtime)
            if not rows:
                logger.warning("API response parsed but no rows found. Switching to mock fallback.")
                return self._mock_queries(runtime)
            return rows
        except (URLError, TimeoutError, ValueError, OSError) as exc:
            logger.exception("Wordstat API call failed, fallback to mock data: %s", exc)
            return self._mock_queries(runtime)

    def _build_payload(self, runtime: RuntimeConfig) -> dict:
        return {
            "queries": runtime.seed_phrases,
            "regions": runtime.region_ids,
            "device": runtime.device,
            "limit": runtime.phrase_limit,
            "include": ["top", "related", "dynamics", "region_distribution"],
        }

    def _parse_response(self, raw: dict, runtime: RuntimeConfig) -> list[QueryRecord]:
        rows: list[QueryRecord] = []
        items = raw.get("result") or raw.get("results") or []
        for item in items:
            seed = item.get("seed") or item.get("query") or ""
            for block_name in ("top_queries", "related_queries"):
                for query in item.get(block_name, []):
                    phrase = query.get("text") or ""
                    if not phrase:
                        continue
                    rows.append(
                        QueryRecord(
                            seed_phrase=seed,
                            source_phrase=phrase,
                            normalized_phrase=phrase,
                            impressions=int(query.get("impressions", 0) or 0),
                            query_type="top" if block_name == "top_queries" else "related",
                            region_id=(runtime.region_ids[0] if runtime.region_ids else None),
                            region_name=(runtime.region_names[0] if runtime.region_names else None),
                            device=runtime.device,
                            source="yandex_wordstat_api",
                            dynamics=query.get("dynamics", {}),
                        )
                    )
        return rows

    def _mock_queries(self, runtime: RuntimeConfig) -> list[QueryRecord]:
        mock_suffixes = [
            ("цена", 430, "top"),
            ("заказать", 300, "top"),
            ("нижний новгород", 210, "related"),
            ("своими руками", 180, "related"),
            ("отзывы", 160, "related"),
        ]
        rows: list[QueryRecord] = []
        for seed in runtime.seed_phrases:
            for suffix, impressions, qtype in mock_suffixes:
                phrase = f"{seed} {suffix}".strip()
                rows.append(
                    QueryRecord(
                        seed_phrase=seed,
                        source_phrase=phrase,
                        normalized_phrase=phrase,
                        impressions=impressions,
                        query_type=qtype,
                        region_id=(runtime.region_ids[0] if runtime.region_ids else None),
                        region_name=(runtime.region_names[0] if runtime.region_names else None),
                        device=runtime.device,
                        source="mock",
                        dynamics={"2026-01": impressions - 30, "2026-02": impressions, "2026-03": impressions + 15},
                    )
                )
        return rows[: runtime.phrase_limit]

    @staticmethod
    def serialize_raw(rows: list[QueryRecord]) -> list[dict]:
        return [asdict(row) for row in rows]
