from __future__ import annotations

import json
import re
from typing import Protocol

from macro_daily.models import Article, ArticleScore, RankedArticle


class ChatClient(Protocol):
    def chat(self, system: str, user: str) -> str: ...


def build_ranking_prompt(article: Article) -> str:
    return f"""
请评估以下宏观投资研究信息是否应进入每日研究日报。

要求：
- 输出 JSON，不要输出 Markdown。
- 不提供买卖建议、收益承诺、个股推荐。
- 只判断信息重要性、研究价值和可能影响。

评分维度：宏观重要性、中国相关性、市场影响、新信息含量、来源可靠性、研究价值。

文章：
标题：{article.title}
来源：{article.source_name}
分类：{article.category}
语言：{article.language}
摘要：{article.summary}
链接：{article.url}

JSON 格式：
{{
  "score": 0,
  "importance": "high|medium|low",
  "category": "central_bank|macro_data|commodity|china_macro|global_macro|other",
  "reason": "为什么重要",
  "market_impact": "可能影响哪些资产或宏观变量",
  "china_relevance": "与中国宏观或中国资产的关系",
  "should_include": true
}}
""".strip()


def parse_json_object(text: str) -> dict:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("AI response did not contain a JSON object")
    return json.loads(match.group(0))


class Ranker:
    def __init__(self, ai_client: ChatClient):
        self.ai_client = ai_client

    def score_article(self, article: Article) -> ArticleScore:
        payload = parse_json_object(
            self.ai_client.chat(
                system="你是宏观研究日报编辑，只做信息筛选，不做投资建议。",
                user=build_ranking_prompt(article),
            )
        )
        return ArticleScore(
            url=article.url,
            score=int(payload["score"]),
            importance=str(payload["importance"]),
            category=str(payload["category"]),
            reason=str(payload["reason"]),
            market_impact=str(payload["market_impact"]),
            china_relevance=str(payload["china_relevance"]),
            should_include=bool(payload["should_include"]),
        )

    def rank(self, articles: list[Article], limit: int) -> list[RankedArticle]:
        ranked: list[RankedArticle] = []
        for article in articles:
            try:
                score = self.score_article(article)
            except Exception as exc:
                print(f"rank failed url={article.url} error={exc}")
                continue
            if score.should_include:
                ranked.append(RankedArticle(article=article, score=score))
        ranked.sort(key=lambda item: (item.score.score * item.article.source_weight), reverse=True)
        return ranked[:limit]
