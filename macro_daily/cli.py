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
