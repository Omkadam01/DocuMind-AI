"""Optional DuckDuckGo web search augmentation."""

from __future__ import annotations

from typing import Dict, List

from app.core.logging import logger


def web_search(query: str, max_results: int = 4) -> List[Dict]:
    if not query.strip():
        return []
    try:
        from duckduckgo_search import DDGS

        with DDGS() as ddgs:
            results = list(ddgs.text(query, max_results=max_results))
        return [
            {
                "title": r.get("title", "").strip(),
                "snippet": r.get("body", "").strip(),
                "url": r.get("href", "").strip(),
            }
            for r in results
            if r.get("href")
        ]
    except Exception as exc:
        logger.warning("Web search unavailable: %s", type(exc).__name__)
        return []
