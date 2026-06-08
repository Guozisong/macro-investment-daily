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
