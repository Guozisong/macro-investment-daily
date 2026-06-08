from __future__ import annotations

import re

from macro_daily.models import Article


def normalize_title(title: str) -> str:
    lowered = title.lower().strip()
    without_punctuation = re.sub(r"[^\w\s\u4e00-\u9fff]", " ", lowered)
    return re.sub(r"\s+", " ", without_punctuation).strip()


def dedupe_articles(articles: list[Article]) -> list[Article]:
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    result: list[Article] = []
    for article in articles:
        title_key = normalize_title(article.title)
        if article.url in seen_urls or title_key in seen_titles:
            continue
        seen_urls.add(article.url)
        seen_titles.add(title_key)
        result.append(article)
    return result
