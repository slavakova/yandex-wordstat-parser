from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

Intent = Literal[
    "commercial_hot",
    "commercial_warm",
    "info",
    "geo",
    "competitor",
    "service_subtype",
    "unclear",
]
Priority = Literal["high", "medium", "low", "trash"]


@dataclass(slots=True)
class QueryRecord:
    seed_phrase: str
    source_phrase: str
    normalized_phrase: str
    impressions: int
    query_type: str
    region_id: int | None
    region_name: str | None
    device: str
    source: str
    intent: Intent = "unclear"
    cluster: str = ""
    priority: Priority = "low"
    minus_flag: bool = False
    notes: str = ""
    recommended_landing: str = ""
    recommended_campaign_type: str = ""
    recommended_ad_group: str = ""
    dynamics: dict[str, int] = field(default_factory=dict)
