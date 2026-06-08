from datetime import datetime, timezone

from macro_daily.digest import DigestGenerator, build_digest_prompt
from macro_daily.models import Article, ArticleScore, RankedArticle


class FakeAIClient:
    def chat(self, system: str, user: str) -> str:
        return "# 全球宏观与中国重点日报\n\n免责声明：本文仅用于信息整理和研究辅助，不构成投资建议。"


def ranked_article() -> RankedArticle:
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
    score = ArticleScore(
        url=article.url,
        score=88,
        importance="high",
        category="central_bank",
        reason="央行政策路径变化",
        market_impact="影响美债和美元",
        china_relevance="影响人民币和出口",
        should_include=True,
    )
    return RankedArticle(article=article, score=score)


def test_build_digest_prompt_contains_sections():
    prompt = build_digest_prompt("2026-06-08", [ranked_article()])

    assert "今日总览" in prompt
    assert "中国重点" in prompt
    assert "Fed signals patience" in prompt


def test_digest_generator_includes_disclaimer():
    digest = DigestGenerator(FakeAIClient()).generate("2026-06-08", [ranked_article()])

    assert "不构成投资建议" in digest
