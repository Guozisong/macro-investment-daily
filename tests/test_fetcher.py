from macro_daily.fetcher import parse_rss_entries
from macro_daily.models import Source


def test_parse_rss_entries_normalizes_articles():
    source = Source(
        id="fed",
        name="Fed",
        type="rss",
        url="https://example.com/rss.xml",
        language="en",
        category="central_bank",
        weight=1.0,
        enabled=True,
    )
    feed = {
        "entries": [
            {
                "title": "Fed signals patience",
                "link": "https://example.com/a",
                "summary": "Inflation remains watched.",
                "published_parsed": (2026, 6, 8, 0, 0, 0, 0, 0, 0),
            }
        ]
    }

    articles = parse_rss_entries(source, feed)

    assert len(articles) == 1
    assert articles[0].title == "Fed signals patience"
    assert articles[0].url == "https://example.com/a"
    assert articles[0].category == "central_bank"
