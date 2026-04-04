from __future__ import annotations

import json
import logging
from datetime import datetime
from dataclasses import asdict
from pathlib import Path
from urllib.error import HTTPError, URLError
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
            "Content-Type": "application/json; charset=utf-8",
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
                status = getattr(response, "status", 200)
                raw = json.loads(body)

            logger.info("Wordstat API status=%s endpoint=%s", status, self.url)
            rows = self._parse_response(raw, runtime)
            if not rows:
                logger.warning("API response parsed but no rows found. Response keys: %s", list(raw.keys()))
                if isinstance(raw, dict) and "error" in raw:
                    self._dump_error_payload(raw, "wordstat_api_error")
                if self.settings.wordstat_strict_mode:
                    return []
                logger.warning("Switching to mock fallback (strict mode disabled).")
                return self._mock_queries(runtime)
            return rows
        except HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            logger.error("Wordstat API HTTPError status=%s body=%s", exc.code, body[:1000])
            try:
                parsed = json.loads(body)
            except ValueError:
                parsed = {"http_status": exc.code, "body": body[:5000]}
            self._dump_error_payload(parsed, "wordstat_http_error")
            if self.settings.wordstat_strict_mode:
                return []
            return self._mock_queries(runtime)
        except (URLError, TimeoutError, ValueError, OSError) as exc:
            logger.exception("Wordstat API call failed, fallback to mock data: %s", exc)
            self._dump_error_payload({"network_error": str(exc)}, "wordstat_network_error")
            if self.settings.wordstat_strict_mode:
                return []
            return self._mock_queries(runtime)

    def _build_payload(self, runtime: RuntimeConfig) -> dict:
        if self.settings.wordstat_api_style == "jsonrpc":
            return {
                "method": "get",
                "params": {
                    "Phrases": runtime.seed_phrases,
                    "GeoID": runtime.region_ids,
                    "Page": {"Limit": runtime.phrase_limit, "Offset": 0},
                },
            }
        return {
            "queries": runtime.seed_phrases,
            "regions": runtime.region_ids,
            "device": runtime.device,
            "limit": runtime.phrase_limit,
            "include": ["top", "related", "dynamics", "region_distribution"],
        }

    def _parse_response(self, raw: dict, runtime: RuntimeConfig) -> list[QueryRecord]:
        rows: list[QueryRecord] = []

        # Generic format (custom/gateway)
        generic_items = raw.get("result") or raw.get("results") or []
        if isinstance(generic_items, list):
            for item in generic_items:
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

        # Yandex Direct JSON-RPC like format
        result_obj = raw.get("result") if isinstance(raw.get("result"), dict) else {}
        phrase_mass = result_obj.get("PhraseMass", []) if isinstance(result_obj, dict) else []
        for item in phrase_mass:
            seed = item.get("Phrase") or ""
            for query in item.get("SearchedWith", []):
                phrase = query.get("Phrase") or ""
                if not phrase:
                    continue
                rows.append(
                    QueryRecord(
                        seed_phrase=seed,
                        source_phrase=phrase,
                        normalized_phrase=phrase,
                        impressions=int(query.get("Shows", 0) or 0),
                        query_type="related",
                        region_id=(runtime.region_ids[0] if runtime.region_ids else None),
                        region_name=(runtime.region_names[0] if runtime.region_names else None),
                        device=runtime.device,
                        source="yandex_direct_api",
                    )
                )
            for query in item.get("SearchedAlso", []):
                phrase = query.get("Phrase") or ""
                if not phrase:
                    continue
                rows.append(
                    QueryRecord(
                        seed_phrase=seed,
                        source_phrase=phrase,
                        normalized_phrase=phrase,
                        impressions=int(query.get("Shows", 0) or 0),
                        query_type="top",
                        region_id=(runtime.region_ids[0] if runtime.region_ids else None),
                        region_name=(runtime.region_names[0] if runtime.region_names else None),
                        device=runtime.device,
                        source="yandex_direct_api",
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

    def _dump_error_payload(self, payload: dict, prefix: str) -> Path:
        self.settings.raw_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        path = self.settings.raw_dir / f"{prefix}_{ts}.json"
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        logger.warning("Saved API error payload to %s", path)
        return path
