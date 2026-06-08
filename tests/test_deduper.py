from datetime import datetime, timezone

from macro_daily.deduper import dedupe_articles, normalize_title
from macro_daily.models import Article


def article(title: str, url: str) -> Article:
    return Article(
        source_id="src",
        source_name="Source",
        title=title,
        url=url,
        published_at=datetime(2026, 6, 8, tzinfo=timezone.utc),
        summary="",
        language="en",
        category="macro",
        source_weight=1.0,
    )


def test_normalize_title():
    assert normalize_title(" Fed   Signals: Patience! ") == "fed signals patience"


def test_dedupe_articles_by_url_and_title():
    articles = [
        article("Fed Signals Patience", "https://example.com/a"),
        article("Fed signals patience!", "https://example.com/b"),
        article("Oil inventories fall", "https://example.com/a"),
    ]

    result = dedupe_articles(articles)

    assert len(result) == 1
    assert result[0].title == "Fed Signals Patience"
