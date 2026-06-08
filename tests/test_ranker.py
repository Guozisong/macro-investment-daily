from datetime import datetime, timezone

from macro_daily.models import Article
from macro_daily.ranker import Ranker, build_ranking_prompt


class FakeAIClient:
    def chat(self, system: str, user: str) -> str:
        return """
        {
          "score": 88,
          "importance": "high",
          "category": "central_bank",
          "reason": "涉及主要央行政策路径变化",
          "market_impact": "可能影响美债收益率和美元",
          "china_relevance": "通过美元和外需影响中国资产",
          "should_include": true
        }
        """


def test_build_ranking_prompt_contains_guardrail():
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

    prompt = build_ranking_prompt(article)

    assert "不提供买卖建议" in prompt
    assert "Fed signals patience" in prompt


def test_ranker_parses_score():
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

    score = Ranker(FakeAIClient()).score_article(article)

    assert score.score == 88
    assert score.should_include is True
    assert score.url == "https://example.com/a"
