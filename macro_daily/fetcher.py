from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from time import mktime

import feedparser

from macro_daily.models import Article, Source, utc_now


def parse_entry_datetime(entry: dict) -> datetime:
    published_parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if published_parsed:
        return datetime.fromtimestamp(mktime(published_parsed), tz=timezone.utc)
    published = entry.get("published") or entry.get("updated")
    if published:
        parsed = parsedate_to_datetime(published)
        if parsed.tzinfo is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed.astimezone(timezone.utc)
    return utc_now()


def parse_rss_entries(source: Source, feed: dict) -> list[Article]:
    articles: list[Article] = []
    for entry in feed.get("entries", []):
        title = str(entry.get("title", "")).strip()
        url = str(entry.get("link", "")).strip()
        if not title or not url:
            continue
        summary = str(entry.get("summary", entry.get("description", ""))).strip()
        articles.append(
            Article(
                source_id=source.id,
                source_name=source.name,
                title=title,
                url=url,
                published_at=parse_entry_datetime(entry),
                summary=summary,
                language=source.language,
                category=source.category,
                source_weight=source.weight,
            )
        )
    return articles


def fetch_source(source: Source) -> list[Article]:
    if source.type != "rss":
        return []
    feed = feedparser.parse(source.url)
    return parse_rss_entries(source, feed)


def fetch_all(sources: list[Source]) -> list[Article]:
    articles: list[Article] = []
    for source in sources:
        try:
            articles.extend(fetch_source(source))
        except Exception as exc:
            print(f"fetch failed source={source.id} error={exc}")
    return articles
