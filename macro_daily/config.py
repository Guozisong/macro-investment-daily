from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml

from macro_daily.models import Source


@dataclass(frozen=True)
class Settings:
    database_path: str
    sources_path: str
    openai_api_key: str
    openai_base_url: str
    openai_model: str
    lark_webhook_url: str
    max_candidates: int
    max_selected: int


def load_settings() -> Settings:
    return Settings(
        database_path=os.getenv("DATABASE_PATH", "./macro_daily.sqlite"),
        sources_path=os.getenv("SOURCES_PATH", "./configs/sources.example.yaml"),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        lark_webhook_url=os.getenv("LARK_WEBHOOK_URL", ""),
        max_candidates=int(os.getenv("MAX_CANDIDATES", "120")),
        max_selected=int(os.getenv("MAX_SELECTED", "15")),
    )


def load_sources(path: str | Path) -> list[Source]:
    payload = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    sources = []
    for item in payload.get("sources", []):
        source = Source(
            id=str(item["id"]),
            name=str(item["name"]),
            type=str(item["type"]),
            url=str(item["url"]),
            language=str(item.get("language", "unknown")),
            category=str(item.get("category", "general")),
            weight=float(item.get("weight", 1.0)),
            enabled=bool(item.get("enabled", True)),
        )
        if source.enabled:
            sources.append(source)
    return sources
