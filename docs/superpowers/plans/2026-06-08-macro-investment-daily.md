# Macro Investment Daily Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a lightweight daily macro investment research digest that fetches public sources, ranks items with AI, generates a Chinese digest, and pushes it to Feishu/Lark.

**Architecture:** A small Python CLI app with focused modules for configuration, storage, fetching, deduplication, ranking, digest generation, and Lark publishing. The MVP uses SQLite for persistence, RSS as the first supported source type, and environment variables for secrets. Tests mock network and AI calls.

**Tech Stack:** Python 3.11+, pytest, pydantic, PyYAML, feedparser, requests, SQLite, OpenAI-compatible chat API, Feishu/Lark custom bot webhook.

---

## File Structure

Create this structure:

```text
macro_daily/
  __init__.py
  cli.py
  config.py
  models.py
  storage.py
  fetcher.py
  deduper.py
  ai_client.py
  ranker.py
  digest.py
  publisher_lark.py
configs/
  sources.example.yaml
tests/
  test_config.py
  test_storage.py
  test_deduper.py
  test_fetcher.py
  test_ranker.py
  test_digest.py
  test_publisher_lark.py
requirements.txt
.env.example
```

Responsibilities:

- `config.py`: load environment variables and source config.
- `models.py`: shared dataclasses for sources, articles, scores, and digest results.
- `storage.py`: SQLite schema, inserts, reads, and run records.
- `fetcher.py`: fetch RSS sources and normalize entries.
- `deduper.py`: URL and title deduplication.
- `ai_client.py`: small OpenAI-compatible HTTP client.
- `ranker.py`: AI scoring prompt and JSON parsing.
- `digest.py`: Chinese digest prompt and fallback digest.
- `publisher_lark.py`: Feishu/Lark webhook publisher.
- `cli.py`: orchestrates the daily run.

---

### Task 1: Project Skeleton and Dependencies

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `macro_daily/__init__.py`
- Create: `configs/sources.example.yaml`
- Create: `tests/test_config.py`

- [ ] **Step 1: Create dependency list**

Create `requirements.txt`:

```text
feedparser==6.0.11
openai==1.84.0
pydantic==2.11.5
PyYAML==6.0.2
pytest==8.4.0
requests==2.32.3
```

- [ ] **Step 2: Create environment example**

Create `.env.example`:

```bash
DATABASE_PATH=./macro_daily.sqlite
SOURCES_PATH=./configs/sources.example.yaml
OPENAI_API_KEY=replace-with-your-key
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4.1-mini
LARK_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/replace-with-token
MAX_CANDIDATES=120
MAX_SELECTED=15
```

- [ ] **Step 3: Create package marker**

Create `macro_daily/__init__.py`:

```python
"""Macro investment daily digest MVP."""
```

- [ ] **Step 4: Create example source config**

Create `configs/sources.example.yaml`:

```yaml
sources:
  - id: fed-speeches
    name: Federal Reserve Speeches
    type: rss
    url: https://www.federalreserve.gov/feeds/speeches.xml
    language: en
    category: central_bank
    weight: 1.0
    enabled: true
  - id: eia-today
    name: EIA Today in Energy
    type: rss
    url: https://www.eia.gov/rss/todayinenergy.xml
    language: en
    category: commodity
    weight: 0.8
    enabled: true
```

- [ ] **Step 5: Add a smoke test for imports**

Create `tests/test_config.py`:

```python
def test_package_imports():
    import macro_daily

    assert macro_daily.__doc__ == "Macro investment daily digest MVP."
```

- [ ] **Step 6: Run smoke test**

Run:

```bash
python -m pytest tests/test_config.py -v
```

Expected: PASS.

---

### Task 2: Models and Configuration Loading

**Files:**
- Create: `macro_daily/models.py`
- Create: `macro_daily/config.py`
- Modify: `tests/test_config.py`

- [ ] **Step 1: Write failing config tests**

Replace `tests/test_config.py` with:

```python
from pathlib import Path

from macro_daily.config import load_sources


def test_load_sources_filters_disabled(tmp_path: Path):
    path = tmp_path / "sources.yaml"
    path.write_text(
        """
sources:
  - id: enabled-source
    name: Enabled Source
    type: rss
    url: https://example.com/rss.xml
    language: en
    category: central_bank
    weight: 1.2
    enabled: true
  - id: disabled-source
    name: Disabled Source
    type: rss
    url: https://example.com/disabled.xml
    language: zh
    category: media
    weight: 0.5
    enabled: false
""",
        encoding="utf-8",
    )

    sources = load_sources(path)

    assert len(sources) == 1
    assert sources[0].id == "enabled-source"
    assert sources[0].weight == 1.2
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_config.py -v
```

Expected: FAIL because `macro_daily.config` does not exist.

- [ ] **Step 3: Implement shared models**

Create `macro_daily/models.py`:

```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    type: str
    url: str
    language: str
    category: str
    weight: float
    enabled: bool


@dataclass(frozen=True)
class Article:
    source_id: str
    source_name: str
    title: str
    url: str
    published_at: datetime
    summary: str
    language: str
    category: str
    source_weight: float


@dataclass(frozen=True)
class ArticleScore:
    url: str
    score: int
    importance: str
    category: str
    reason: str
    market_impact: str
    china_relevance: str
    should_include: bool


@dataclass(frozen=True)
class RankedArticle:
    article: Article
    score: ArticleScore


def utc_now() -> datetime:
    return datetime.now(timezone.utc)
```

- [ ] **Step 4: Implement config loading**

Create `macro_daily/config.py`:

```python
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import yaml

from macro_daily.models import Source


@dataclass(frozen=True)
class Settings:
    database_path: str
    sources_path: str
    openai_api_key: str
    openai_base_url: str
    openai_model: str
    lark_webhook_url: str
    max_candidates: int
    max_selected: int


def load_settings() -> Settings:
    return Settings(
        database_path=os.getenv("DATABASE_PATH", "./macro_daily.sqlite"),
        sources_path=os.getenv("SOURCES_PATH", "./configs/sources.example.yaml"),
        openai_api_key=os.getenv("OPENAI_API_KEY", ""),
        openai_base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        openai_model=os.getenv("OPENAI_MODEL", "gpt-4.1-mini"),
        lark_webhook_url=os.getenv("LARK_WEBHOOK_URL", ""),
        max_candidates=int(os.getenv("MAX_CANDIDATES", "120")),
        max_selected=int(os.getenv("MAX_SELECTED", "15")),
    )


def load_sources(path: str | Path) -> list[Source]:
    payload = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    sources = []
    for item in payload.get("sources", []):
        source = Source(
            id=str(item["id"]),
            name=str(item["name"]),
            type=str(item["type"]),
            url=str(item["url"]),
            language=str(item.get("language", "unknown")),
            category=str(item.get("category", "general")),
            weight=float(item.get("weight", 1.0)),
            enabled=bool(item.get("enabled", True)),
        )
        if source.enabled:
            sources.append(source)
    return sources
```

- [ ] **Step 5: Run config tests**

Run:

```bash
python -m pytest tests/test_config.py -v
```

Expected: PASS.

---

### Task 3: SQLite Storage

**Files:**
- Create: `macro_daily/storage.py`
- Create: `tests/test_storage.py`

- [ ] **Step 1: Write failing storage tests**

Create `tests/test_storage.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_storage.py -v
```

Expected: FAIL because `macro_daily.storage` does not exist.

- [ ] **Step 3: Implement storage**

Create `macro_daily/storage.py`:

```python
from __future__ import annotations

import sqlite3
from datetime import datetime

from macro_daily.models import Article, utc_now


class Storage:
    def __init__(self, database_path: str):
        self.database_path = database_path

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        return conn

    def init_schema(self) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS articles (
                    url TEXT PRIMARY KEY,
                    source_id TEXT NOT NULL,
                    source_name TEXT NOT NULL,
                    title TEXT NOT NULL,
                    published_at TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    language TEXT NOT NULL,
                    category TEXT NOT NULL,
                    source_weight REAL NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS digests (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    digest_date TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def upsert_articles(self, articles: list[Article]) -> int:
        inserted = 0
        with self.connect() as conn:
            for article in articles:
                cursor = conn.execute(
                    """
                    INSERT OR IGNORE INTO articles (
                        url, source_id, source_name, title, published_at, summary,
                        language, category, source_weight, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        article.url,
                        article.source_id,
                        article.source_name,
                        article.title,
                        article.published_at.isoformat(),
                        article.summary,
                        article.language,
                        article.category,
                        article.source_weight,
                        utc_now().isoformat(),
                    ),
                )
                inserted += cursor.rowcount
        return inserted

    def list_recent_articles(self, limit: int) -> list[Article]:
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM articles
                ORDER BY published_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            Article(
                source_id=row["source_id"],
                source_name=row["source_name"],
                title=row["title"],
                url=row["url"],
                published_at=datetime.fromisoformat(row["published_at"]),
                summary=row["summary"],
                language=row["language"],
                category=row["category"],
                source_weight=float(row["source_weight"]),
            )
            for row in rows
        ]

    def save_digest(self, digest_date: str, content: str) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO digests (digest_date, content, created_at)
                VALUES (?, ?, ?)
                """,
                (digest_date, content, utc_now().isoformat()),
            )
```

- [ ] **Step 4: Run storage tests**

Run:

```bash
python -m pytest tests/test_storage.py -v
```

Expected: PASS.

---

### Task 4: RSS Fetching

**Files:**
- Create: `macro_daily/fetcher.py`
- Create: `tests/test_fetcher.py`

- [ ] **Step 1: Write failing fetcher test**

Create `tests/test_fetcher.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_fetcher.py -v
```

Expected: FAIL because `macro_daily.fetcher` does not exist.

- [ ] **Step 3: Implement fetcher**

Create `macro_daily/fetcher.py`:

```python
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
```

- [ ] **Step 4: Run fetcher tests**

Run:

```bash
python -m pytest tests/test_fetcher.py -v
```

Expected: PASS.

---

### Task 5: Deduplication

**Files:**
- Create: `macro_daily/deduper.py`
- Create: `tests/test_deduper.py`

- [ ] **Step 1: Write failing deduper tests**

Create `tests/test_deduper.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_deduper.py -v
```

Expected: FAIL because `macro_daily.deduper` does not exist.

- [ ] **Step 3: Implement deduper**

Create `macro_daily/deduper.py`:

```python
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
```

- [ ] **Step 4: Run deduper tests**

Run:

```bash
python -m pytest tests/test_deduper.py -v
```

Expected: PASS.

---

### Task 6: AI Client and Ranking

**Files:**
- Create: `macro_daily/ai_client.py`
- Create: `macro_daily/ranker.py`
- Create: `tests/test_ranker.py`

- [ ] **Step 1: Write failing ranker test**

Create `tests/test_ranker.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_ranker.py -v
```

Expected: FAIL because ranker does not exist.

- [ ] **Step 3: Implement AI client**

Create `macro_daily/ai_client.py`:

```python
from __future__ import annotations

from openai import OpenAI


class AIClient:
    def __init__(self, api_key: str, base_url: str, model: str):
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model

    def chat(self, system: str, user: str) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.2,
        )
        return response.choices[0].message.content or ""
```

- [ ] **Step 4: Implement ranker**

Create `macro_daily/ranker.py`:

```python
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
```

- [ ] **Step 5: Run ranker tests**

Run:

```bash
python -m pytest tests/test_ranker.py -v
```

Expected: PASS.

---

### Task 7: Digest Generation

**Files:**
- Create: `macro_daily/digest.py`
- Create: `tests/test_digest.py`

- [ ] **Step 1: Write failing digest tests**

Create `tests/test_digest.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_digest.py -v
```

Expected: FAIL because digest module does not exist.

- [ ] **Step 3: Implement digest generator**

Create `macro_daily/digest.py`:

```python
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
```

- [ ] **Step 4: Run digest tests**

Run:

```bash
python -m pytest tests/test_digest.py -v
```

Expected: PASS.

---

### Task 8: Lark Publisher

**Files:**
- Create: `macro_daily/publisher_lark.py`
- Create: `tests/test_publisher_lark.py`

- [ ] **Step 1: Write failing publisher test**

Create `tests/test_publisher_lark.py`:

```python
from macro_daily.publisher_lark import build_lark_payload


def test_build_lark_payload_uses_post_message():
    payload = build_lark_payload("# 日报\n\n内容")

    assert payload["msg_type"] == "post"
    assert payload["content"]["post"]["zh_cn"]["title"] == "全球宏观与中国重点日报"
    assert payload["content"]["post"]["zh_cn"]["content"][0][0]["tag"] == "text"
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```bash
python -m pytest tests/test_publisher_lark.py -v
```

Expected: FAIL because publisher module does not exist.

- [ ] **Step 3: Implement Lark publisher**

Create `macro_daily/publisher_lark.py`:

```python
from __future__ import annotations

import requests


def build_lark_payload(markdown_text: str) -> dict:
    return {
        "msg_type": "post",
        "content": {
            "post": {
                "zh_cn": {
                    "title": "全球宏观与中国重点日报",
                    "content": [[{"tag": "text", "text": markdown_text}]],
                }
            }
        },
    }


def publish_to_lark(webhook_url: str, markdown_text: str) -> None:
    if not webhook_url:
        raise ValueError("LARK_WEBHOOK_URL is required")
    response = requests.post(webhook_url, json=build_lark_payload(markdown_text), timeout=20)
    response.raise_for_status()
```

- [ ] **Step 4: Run publisher tests**

Run:

```bash
python -m pytest tests/test_publisher_lark.py -v
```

Expected: PASS.

---

### Task 9: CLI Orchestration

**Files:**
- Create: `macro_daily/cli.py`

- [ ] **Step 1: Implement CLI orchestration**

Create `macro_daily/cli.py`:

```python
from __future__ import annotations

from datetime import date

from macro_daily.ai_client import AIClient
from macro_daily.config import load_settings, load_sources
from macro_daily.deduper import dedupe_articles
from macro_daily.digest import DigestGenerator
from macro_daily.fetcher import fetch_all
from macro_daily.publisher_lark import publish_to_lark
from macro_daily.ranker import Ranker
from macro_daily.storage import Storage


def run_daily() -> str:
    settings = load_settings()
    storage = Storage(settings.database_path)
    storage.init_schema()

    sources = load_sources(settings.sources_path)
    fetched = fetch_all(sources)
    unique_articles = dedupe_articles(fetched)
    storage.upsert_articles(unique_articles)

    candidates = storage.list_recent_articles(limit=settings.max_candidates)
    ai_client = AIClient(
        api_key=settings.openai_api_key,
        base_url=settings.openai_base_url,
        model=settings.openai_model,
    )
    ranked = Ranker(ai_client).rank(candidates, limit=settings.max_selected)
    digest_date = date.today().isoformat()
    digest = DigestGenerator(ai_client).generate(digest_date, ranked)
    storage.save_digest(digest_date, digest)
    publish_to_lark(settings.lark_webhook_url, digest)
    return digest


if __name__ == "__main__":
    run_daily()
```

- [ ] **Step 2: Run all tests**

Run:

```bash
python -m pytest -v
```

Expected: PASS.

- [ ] **Step 3: Run CLI with real environment**

Run after exporting environment variables or loading `.env` manually:

```bash
python -m macro_daily.cli
```

Expected: A digest is saved to SQLite and pushed to the configured Feishu/Lark bot.

---

### Task 10: Operational Notes

**Files:**
- Create: `README.md`

- [ ] **Step 1: Create README**

Create `README.md`:

```markdown
# Macro Investment Daily

Lightweight global macro and China-focused research digest.

## Scope

This project fetches public sources, ranks macro-relevant items with AI, generates a Chinese research digest, and pushes it to Feishu/Lark. It is for information organization and research assistance only. It does not provide investment advice.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Export environment variables from `.env`, then run:

```bash
python -m macro_daily.cli
```

## Scheduling

Run daily with cron:

```cron
0 7 * * * cd /path/to/project && /path/to/project/.venv/bin/python -m macro_daily.cli
```

## Source Policy

- Prefer RSS and public APIs.
- Do not bypass login, CAPTCHA, paywalls, or explicit anti-crawling restrictions.
- Keep fetch frequency low.

## Disclaimer

Generated digests are for information organization and research assistance only and do not constitute investment advice.
```

- [ ] **Step 2: Run all tests one final time**

Run:

```bash
python -m pytest -v
```

Expected: PASS.

---

## Self-Review

- Spec coverage: source config, RSS fetching, storage, dedupe, AI scoring, digest generation, Lark push, safety boundaries, and success criteria are all covered.
- Placeholder scan: no TBD/TODO/fill-in-later language is used in the implementation steps.
- Type consistency: `Article`, `ArticleScore`, and `RankedArticle` are defined once in `models.py` and reused consistently.
- Scope check: the plan stays within the lightweight MVP and does not add user accounts, a web backend, or large-scale crawling.
