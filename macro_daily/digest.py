from __future__ import annotations

from typing import Protocol

from macro_daily.models import RankedArticle


class ChatClient(Protocol):
    def chat(self, system: str, user: str) -> str: ...


def build_digest_prompt(digest_date: str, ranked_articles: list[RankedArticle]) -> str:
    items = []
    for index, item in enumerate(ranked_articles, start=1):
        article = item.article
        score = item.score
        items.append(
            f"""
{index}. {article.title}
来源：{article.source_name}
分类：{score.category}
评分：{score.score}
入选理由：{score.reason}
市场影响：{score.market_impact}
中国相关性：{score.china_relevance}
摘要：{article.summary}
链接：{article.url}
""".strip()
        )

    joined_items = "\n\n".join(items)
    return f"""
请基于候选内容生成一份中文宏观研究日报。

硬性要求：
- 不提供买卖建议、收益承诺、个股推荐。
- 必须包含免责声明：本文仅用于信息整理和研究辅助，不构成投资建议。
- 保留原文链接。
- 输出 Markdown。

日报日期：{digest_date}

结构：
# 全球宏观与中国重点日报
日期：{digest_date}

免责声明：本文仅用于信息整理和研究辅助，不构成投资建议。

## 今日总览
## 最重要的 3 条
## 中国重点
## 全球宏观
## 大宗商品
## 今日需要继续跟踪
## 原文列表

候选内容：
{joined_items}
""".strip()


class DigestGenerator:
    def __init__(self, ai_client: ChatClient):
        self.ai_client = ai_client

    def generate(self, digest_date: str, ranked_articles: list[RankedArticle]) -> str:
        if not ranked_articles:
            return (
                f"# 全球宏观与中国重点日报\n日期：{digest_date}\n\n"
                "免责声明：本文仅用于信息整理和研究辅助，不构成投资建议。\n\n"
                "今日没有筛选到足够高质量的公开信息。"
            )
        content = self.ai_client.chat(
            system="你是宏观研究日报编辑，只做信息整理和研究辅助。",
            user=build_digest_prompt(digest_date, ranked_articles),
        )
        if "不构成投资建议" not in content:
            content = "免责声明：本文仅用于信息整理和研究辅助，不构成投资建议。\n\n" + content
        return content
