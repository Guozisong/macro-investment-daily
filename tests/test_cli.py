from datetime import datetime, timezone

from macro_daily.config import Settings
from macro_daily.models import Article, ArticleScore, RankedArticle, Source


def test_run_daily_orchestrates_pipeline(monkeypatch):
    from macro_daily import cli

    calls = []
    article = Article(
        source_id="fed",
        source_name="Fed",
        title="Fed signals patience",
        url="https://example.com/a",
        published_at=datetime(2026, 6, 8, tzinfo=timezone.utc),
        summary="Inflation remains watched.",
        language="en",
        category="central_bank",
        source_weight=1.0,
    )
    ranked = RankedArticle(
        article=article,
        score=ArticleScore(
            url=article.url,
            score=88,
            importance="high",
            category="central_bank",
            reason="央行政策路径变化",
            market_impact="影响美债和美元",
            china_relevance="影响人民币和出口",
            should_include=True,
        ),
    )
    source = Source("fed", "Fed", "rss", "https://example.com/rss.xml", "en", "central_bank", 1.0, True)
    settings = Settings("db.sqlite", "sources.yaml", "key", "https://example.com/v1", "model", "hook", 120, 15)

    class FakeStorage:
        def __init__(self, database_path):
            calls.append(("storage", database_path))

        def init_schema(self):
            calls.append(("init_schema",))

        def upsert_articles(self, articles):
            calls.append(("upsert", len(articles)))
            return len(articles)

        def list_recent_articles(self, limit):
            calls.append(("list_recent", limit))
            return [article]

        def save_digest(self, digest_date, content):
            calls.append(("save_digest", content))

    class FakeRanker:
        def __init__(self, ai_client):
            calls.append(("ranker",))

        def rank(self, articles, limit):
            calls.append(("rank", len(articles), limit))
            return [ranked]

    class FakeDigestGenerator:
        def __init__(self, ai_client):
            calls.append(("digest_generator",))

        def generate(self, digest_date, ranked_articles):
            calls.append(("generate", len(ranked_articles)))
            return "digest text"

    monkeypatch.setattr(cli, "load_settings", lambda: settings)
    monkeypatch.setattr(cli, "load_sources", lambda path: [source])
    monkeypatch.setattr(cli, "fetch_all", lambda sources: [article])
    monkeypatch.setattr(cli, "dedupe_articles", lambda articles: articles)
    monkeypatch.setattr(cli, "Storage", FakeStorage)
    monkeypatch.setattr(cli, "AIClient", lambda api_key, base_url, model: object())
    monkeypatch.setattr(cli, "Ranker", FakeRanker)
    monkeypatch.setattr(cli, "DigestGenerator", FakeDigestGenerator)
    monkeypatch.setattr(cli, "publish_to_lark", lambda webhook_url, digest: calls.append(("publish", webhook_url, digest)))

    result = cli.run_daily()

    assert result == "digest text"
    assert ("upsert", 1) in calls
    assert ("rank", 1, 15) in calls
    assert ("publish", "hook", "digest text") in calls
