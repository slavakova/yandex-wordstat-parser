from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from app.clients.yandex_wordstat import YandexWordstatClient
from app.config import RuntimeConfig, Settings
from app.models import QueryRecord


class QueryCollector:
    def __init__(self, client: YandexWordstatClient, settings: Settings) -> None:
        self.client = client
        self.settings = settings

    def collect(self, runtime: RuntimeConfig) -> list[QueryRecord]:
        rows = self.client.fetch_queries(runtime)
        self._save_raw(rows)
        return rows

    def _save_raw(self, rows: list[QueryRecord]) -> None:
        self.settings.raw_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        path = self.settings.raw_dir / f"wordstat_raw_{ts}.json"
        payload = self.client.serialize_raw(rows)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
