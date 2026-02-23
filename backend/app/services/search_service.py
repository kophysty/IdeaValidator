"""
DuckDuckGo Search Service.

Provides async wrapper functions for DuckDuckGo web search and news search
using the duckduckgo-search library. Includes rate limiting (configurable delay
between requests) and graceful error handling.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Optional

from duckduckgo_search import DDGS
from duckduckgo_search.exceptions import DuckDuckGoSearchException

from app.config import settings

logger = logging.getLogger(__name__)


@dataclass
class SearchResult:
    """Structured search result with title, url, and snippet."""

    title: str
    url: str
    snippet: str

    def to_dict(self) -> dict[str, str]:
        """Convert to dictionary for JSON serialization."""
        return {
            "title": self.title,
            "url": self.url,
            "snippet": self.snippet,
        }


@dataclass
class NewsResult:
    """Structured news search result with additional date and source fields."""

    title: str
    url: str
    snippet: str
    date: str = ""
    source: str = ""
    image: str = ""

    def to_dict(self) -> dict[str, str]:
        """Convert to dictionary for JSON serialization."""
        return {
            "title": self.title,
            "url": self.url,
            "snippet": self.snippet,
            "date": self.date,
            "source": self.source,
            "image": self.image,
        }


class SearchService:
    """
    Async DuckDuckGo search service with rate limiting.

    Rate limits requests by enforcing a configurable delay (default 2.5s)
    between consecutive DuckDuckGo API calls. All search methods are async
    and run the synchronous DDGS library in a thread pool executor.
    """

    def __init__(self, delay: float | None = None) -> None:
        """
        Initialize the search service.

        Args:
            delay: Seconds to wait between requests. Defaults to settings.SEARCH_DELAY.
        """
        self._delay = delay if delay is not None else settings.SEARCH_DELAY
        self._last_request_time: float = 0.0
        self._lock = asyncio.Lock()

    async def _rate_limit(self) -> None:
        """Enforce rate limiting between requests."""
        async with self._lock:
            now = time.monotonic()
            elapsed = now - self._last_request_time
            if elapsed < self._delay and self._last_request_time > 0:
                wait_time = self._delay - elapsed
                logger.debug(f"Rate limiting: waiting {wait_time:.1f}s before next request")
                await asyncio.sleep(wait_time)
            self._last_request_time = time.monotonic()

    async def web_search(
        self,
        query: str,
        max_results: int = 10,
        region: str | None = None,
        timelimit: str | None = None,
    ) -> list[SearchResult]:
        """
        Perform an async DuckDuckGo web search.

        Args:
            query: Search query string.
            max_results: Maximum number of results to return. Defaults to 10.
            region: Search region (e.g., "us-en", "ru-ru"). Defaults to None.
            timelimit: Time limit filter - "d" (day), "w" (week), "m" (month), "y" (year).
                Defaults to None.

        Returns:
            List of SearchResult objects. Returns empty list on error.
        """
        if not query or not query.strip():
            logger.warning("Empty query provided to web_search")
            return []

        await self._rate_limit()

        try:
            raw_results = await asyncio.to_thread(
                self._sync_web_search, query, max_results, region, timelimit
            )
            results = []
            for item in raw_results:
                results.append(
                    SearchResult(
                        title=item.get("title", ""),
                        url=item.get("href", item.get("url", "")),
                        snippet=item.get("body", ""),
                    )
                )
            logger.info(f"Web search for '{query}': {len(results)} results")
            return results

        except DuckDuckGoSearchException as e:
            logger.error(f"DuckDuckGo search error for '{query}': {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error in web_search for '{query}': {e}")
            return []

    async def news_search(
        self,
        query: str,
        max_results: int = 5,
        region: str = "us-en",
        timelimit: str | None = None,
    ) -> list[NewsResult]:
        """
        Perform an async DuckDuckGo news search.

        Args:
            query: Search query string.
            max_results: Maximum number of results to return. Defaults to 5.
            region: Search region. Defaults to "us-en".
            timelimit: Time limit filter - "d" (day), "w" (week), "m" (month).
                Defaults to None.

        Returns:
            List of NewsResult objects. Returns empty list on error.
        """
        if not query or not query.strip():
            logger.warning("Empty query provided to news_search")
            return []

        await self._rate_limit()

        try:
            raw_results = await asyncio.to_thread(
                self._sync_news_search, query, max_results, region, timelimit
            )
            results = []
            for item in raw_results:
                results.append(
                    NewsResult(
                        title=item.get("title", ""),
                        url=item.get("url", ""),
                        snippet=item.get("body", ""),
                        date=item.get("date", ""),
                        source=item.get("source", ""),
                        image=item.get("image", ""),
                    )
                )
            logger.info(f"News search for '{query}': {len(results)} results")
            return results

        except DuckDuckGoSearchException as e:
            logger.error(f"DuckDuckGo news search error for '{query}': {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error in news_search for '{query}': {e}")
            return []

    @staticmethod
    def _sync_web_search(
        query: str,
        max_results: int,
        region: str | None,
        timelimit: str | None,
    ) -> list[dict[str, str]]:
        """Synchronous web search wrapper (runs in thread pool)."""
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            with DDGS() as ddgs:
                return ddgs.text(
                    keywords=query,
                    max_results=max_results,
                    region=region,
                    timelimit=timelimit,
                )

    @staticmethod
    def _sync_news_search(
        query: str,
        max_results: int,
        region: str,
        timelimit: str | None,
    ) -> list[dict[str, str]]:
        """Synchronous news search wrapper (runs in thread pool)."""
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            with DDGS() as ddgs:
                return ddgs.news(
                    keywords=query,
                    max_results=max_results,
                    region=region,
                    timelimit=timelimit,
                )


# Module-level singleton instance
search_service = SearchService()
