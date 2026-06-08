from datetime import datetime, timezone

from macro_daily.models import Article
from macro_daily.storage import Storage


def make_article(url: str) -> Article:
    return Article(
        source_id="fed",
        source_name="Fed",
        title="Fed signals patience",
        url=url,
        published_at=datetime(2026, 6, 8, tzinfo=timezone.utc),
        summary="Policy makers discussed inflation risks.",
        language="en",
        category="central_bank",
        source_weight=1.0,
    )


def test_storage_inserts_articles_once(tmp_path):
    storage = Storage(str(tmp_path / "test.sqlite"))
    storage.init_schema()

    inserted_first = storage.upsert_articles([make_article("https://example.com/a")])
    inserted_second = storage.upsert_articles([make_article("https://example.com/a")])

    assert inserted_first == 1
    assert inserted_second == 0
    assert len(storage.list_recent_articles(limit=10)) == 1
