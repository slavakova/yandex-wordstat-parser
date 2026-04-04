from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

RunMode = Literal["seo", "search", "rsya", "all"]


def _load_dotenv(path: str = ".env") -> None:
    """Minimal .env loader to avoid external dependency."""
    env_path = Path(path)
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        raw = line.strip()
        if not raw or raw.startswith("#") or "=" not in raw:
            continue
        key, value = raw.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


_load_dotenv()


@dataclass(slots=True)
class Settings:
    yandex_access_token: str = field(default_factory=lambda: os.getenv("YANDEX_ACCESS_TOKEN", ""))
    yandex_login: str = field(default_factory=lambda: os.getenv("YANDEX_LOGIN", ""))
    wordstat_base_url: str = field(default_factory=lambda: os.getenv("WORDSTAT_BASE_URL", "https://api.direct.yandex.com/json/v5"))
    wordstat_endpoint: str = field(default_factory=lambda: os.getenv("WORDSTAT_ENDPOINT", "keywordsresearch"))
    wordstat_timeout_seconds: int = field(default_factory=lambda: int(os.getenv("WORDSTAT_TIMEOUT_SECONDS", "30")))
    wordstat_use_mock: bool = field(default_factory=lambda: os.getenv("WORDSTAT_USE_MOCK", "false").lower() == "true")
    wordstat_api_style: str = field(default_factory=lambda: os.getenv("WORDSTAT_API_STYLE", "jsonrpc"))
    wordstat_strict_mode: bool = field(default_factory=lambda: os.getenv("WORDSTAT_STRICT_MODE", "false").lower() == "true")
    default_output_dir: str = field(default_factory=lambda: os.getenv("DEFAULT_OUTPUT_DIR", "data/export"))

    @property
    def raw_dir(self) -> Path:
        return Path("data/raw")

    @property
    def processed_dir(self) -> Path:
        return Path("data/processed")


@dataclass(slots=True)
class RuntimeConfig:
    seed_phrases: list[str]
    region_ids: list[int] = field(default_factory=list)
    region_names: list[str] = field(default_factory=list)
    device: str = "all"
    phrase_limit: int = 200
    mode: RunMode = "all"
    domain: str | None = None
    stop_words: set[str] = field(default_factory=set)
    minus_phrases: set[str] = field(default_factory=set)
