"""
Reddit RSS Search Service.

Fetches Reddit discussions via RSS feeds using feedparser.
Searches across startup-related subreddits (startups, SaaS, Entrepreneur).
Uses httpx for async HTTP requests with proper User-Agent and error handling.

URL pattern:
  https://www.reddit.com/r/{subreddit}/search/.rss?q={query}&sort=relevance&t=year
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from html import unescape
from typing import Optional
from urllib.parse import quote_plus

import feedparser
import httpx

logger = logging.getLogger(__name__)

# Default subreddits to search for startup ideas
DEFAULT_SUBREDDITS: list[str] = ["startups", "SaaS", "Entrepreneur"]

# Reddit RSS URL pattern
REDDIT_RSS_URL = (
    "https://www.reddit.com/r/{subreddit}/search/.rss"
    "?q={query}&sort=relevance&t=year"
)

# Reasonable timeout for Reddit requests (seconds)
REQUEST_TIMEOUT = 15.0

# User-Agent header — Reddit blocks requests without a descriptive UA
USER_AGENT = "IdeaValidator/1.0 (startup idea research tool)"


@dataclass
class RedditPost:
    """Structured Reddit discussion result."""

    title: str
    link: str
    summary: str
    subreddit: str
    author: str = ""
    published: str = ""

    def to_dict(self) -> dict[str, str]:
        """Convert to dictionary for JSON serialization."""
        return {
            "title": self.title,
            "link": self.link,
            "summary": self.summary,
            "subreddit": self.subreddit,
            "author": self.author,
            "published": self.published,
        }


def _clean_html(raw_html: str) -> str:
    """Strip HTML tags and unescape entities from RSS content."""
    if not raw_html:
        return ""
    # Remove HTML tags
    clean = re.sub(r"<[^>]+>", " ", raw_html)
    # Unescape HTML entities
    clean = unescape(clean)
    # Collapse whitespace
    clean = re.sub(r"\s+", " ", clean).strip()
    # Truncate long summaries
    if len(clean) > 500:
        clean = clean[:497] + "..."
    return clean


async def _fetch_subreddit_rss(
    client: httpx.AsyncClient,
    query: str,
    subreddit: str,
) -> list[RedditPost]:
    """
    Fetch and parse RSS feed for a single subreddit search.

    Args:
        client: Shared httpx async client.
        query: Search query string.
        subreddit: Subreddit name (without r/ prefix).

    Returns:
        List of RedditPost objects from this subreddit. Empty list on error.
    """
    url = REDDIT_RSS_URL.format(
        subreddit=subreddit,
        query=quote_plus(query),
    )

    try:
        response = await client.get(url)
        response.raise_for_status()

        # feedparser is synchronous — run in thread pool
        feed = await asyncio.to_thread(feedparser.parse, response.text)

        posts: list[RedditPost] = []
        for entry in feed.entries:
            title = entry.get("title", "").strip()
            link = entry.get("link", "").strip()

            # Extract summary from content or summary field
            summary_raw = ""
            if hasattr(entry, "content") and entry.content:
                summary_raw = entry.content[0].get("value", "")
            elif hasattr(entry, "summary"):
                summary_raw = entry.get("summary", "")

            summary = _clean_html(summary_raw)

            # Extract author (Reddit format: /u/username)
            author = ""
            if hasattr(entry, "author"):
                author = entry.author
                # Clean up Reddit author format
                if author.startswith("/u/"):
                    author = author[3:]

            # Published date
            published = entry.get("published", "")

            if title and link:
                posts.append(
                    RedditPost(
                        title=title,
                        link=link,
                        summary=summary,
                        subreddit=subreddit,
                        author=author,
                        published=published,
                    )
                )

        logger.info(
            f"Reddit RSS r/{subreddit} for '{query}': {len(posts)} posts"
        )
        return posts

    except httpx.HTTPStatusError as e:
        logger.warning(
            f"Reddit RSS HTTP error for r/{subreddit} "
            f"(status {e.response.status_code}): {e}"
        )
        return []
    except httpx.RequestError as e:
        logger.warning(
            f"Reddit RSS request error for r/{subreddit}: {e}"
        )
        return []
    except Exception as e:
        logger.error(
            f"Unexpected error fetching Reddit RSS for r/{subreddit}: {e}"
        )
        return []


async def search_reddit(
    query: str,
    subreddits: list[str] | None = None,
) -> list[RedditPost]:
    """
    Search Reddit discussions via RSS feeds across multiple subreddits.

    Fetches RSS feeds concurrently from the specified subreddits and combines
    the results. Uses httpx for async HTTP and feedparser for RSS parsing.

    Args:
        query: Search query string.
        subreddits: List of subreddit names to search.
            Defaults to ['startups', 'SaaS', 'Entrepreneur'].

    Returns:
        Combined list of RedditPost objects from all subreddits.
        Returns empty list if query is empty or all feeds fail.
    """
    if not query or not query.strip():
        logger.warning("Empty query provided to search_reddit")
        return []

    if subreddits is None:
        subreddits = DEFAULT_SUBREDDITS

    logger.info(
        f"Searching Reddit RSS for '{query}' in subreddits: {subreddits}"
    )

    all_posts: list[RedditPost] = []

    async with httpx.AsyncClient(
        timeout=REQUEST_TIMEOUT,
        headers={"User-Agent": USER_AGENT},
        follow_redirects=True,
    ) as client:
        # Fetch all subreddits concurrently
        tasks = [
            _fetch_subreddit_rss(client, query, sub)
            for sub in subreddits
        ]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        for i, result in enumerate(results):
            if isinstance(result, Exception):
                logger.error(
                    f"Exception fetching r/{subreddits[i]}: {result}"
                )
            elif isinstance(result, list):
                all_posts.extend(result)

    # Deduplicate by link URL
    seen_links: set[str] = set()
    unique_posts: list[RedditPost] = []
    for post in all_posts:
        if post.link not in seen_links:
            seen_links.add(post.link)
            unique_posts.append(post)

    logger.info(
        f"Reddit search for '{query}': "
        f"{len(unique_posts)} unique posts from {len(subreddits)} subreddits"
    )
    return unique_posts


class RedditService:
    """
    Reddit RSS search service with singleton pattern.

    Wraps the search_reddit function for consistency with other services
    in the application.
    """

    def __init__(
        self,
        default_subreddits: list[str] | None = None,
    ) -> None:
        """
        Initialize the Reddit service.

        Args:
            default_subreddits: Default subreddit list. Uses module default if None.
        """
        self._default_subreddits = default_subreddits or DEFAULT_SUBREDDITS

    @property
    def default_subreddits(self) -> list[str]:
        """Get the configured default subreddits."""
        return self._default_subreddits

    async def search(
        self,
        query: str,
        subreddits: list[str] | None = None,
    ) -> list[RedditPost]:
        """
        Search Reddit discussions via RSS feeds.

        Args:
            query: Search query string.
            subreddits: Override default subreddits. Uses configured defaults if None.

        Returns:
            List of RedditPost objects.
        """
        return await search_reddit(
            query=query,
            subreddits=subreddits or self._default_subreddits,
        )


# Module-level singleton instance
reddit_service = RedditService()
