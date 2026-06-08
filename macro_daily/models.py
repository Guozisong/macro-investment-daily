from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    type: str
    url: str
    language: str
    category: str
    weight: float
    enabled: bool


@dataclass(frozen=True)
class Article:
    source_id: str
    source_name: str
    title: str
    url: str
    published_at: datetime
    summary: str
    language: str
    category: str
    source_weight: float


@dataclass(frozen=True)
class ArticleScore:
    url: str
    score: int
    importance: str
    category: str
    reason: str
    market_impact: str
    china_relevance: str
    should_include: bool


@dataclass(frozen=True)
class RankedArticle:
    article: Article
    score: ArticleScore


def utc_now() -> datetime:
    return datetime.now(timezone.utc)
