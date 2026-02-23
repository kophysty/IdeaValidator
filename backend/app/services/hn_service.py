"""
HackerNews Algolia API Service.

Searches HackerNews via the Algolia API for stories related to a query.
Endpoint: https://hn.algolia.com/api/v1/search
Extracts title, url, points, num_comments from hits.
Filters stories with 10+ points for relevance.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

import httpx

logger = logging.getLogger(__name__)

# HackerNews Algolia API endpoint
HN_ALGOLIA_URL = "https://hn.algolia.com/api/v1/search"

# Reasonable timeout for HN requests (seconds)
REQUEST_TIMEOUT = 15.0

# User-Agent header
USER_AGENT = "IdeaValidator/1.0 (startup idea research tool)"

# Minimum points threshold for relevance filtering
MIN_POINTS = 10


@dataclass
class HNStory:
    """Structured HackerNews story result."""

    title: str
    url: str
    points: int
    num_comments: int
    author: str = ""
    objectID: str = ""

    def to_dict(self) -> dict[str, str | int]:
        """Convert to dictionary for JSON serialization."""
        return {
            "title": self.title,
            "url": self.url,
            "points": self.points,
            "num_comments": self.num_comments,
            "author": self.author,
            "objectID": self.objectID,
        }


async def search_hn(
    query: str,
    hits_per_page: int = 10,
    min_points: int = MIN_POINTS,
) -> list[HNStory]:
    """
    Search HackerNews stories via the Algolia API.

    Performs an async HTTP GET to the Algolia HN Search API, parses
    the JSON response, and extracts relevant story data. Filters
    results to only include stories with the specified minimum points.

    Args:
        query: Search query string.
        hits_per_page: Maximum number of results to request from API.
            Defaults to 10.
        min_points: Minimum points (upvotes) for a story to be included.
            Defaults to 10.

    Returns:
        List of HNStory objects matching the query with sufficient points.
        Returns empty list if query is empty or on error.
    """
    if not query or not query.strip():
        logger.warning("Empty query provided to search_hn")
        return []

    params = {
        "query": query.strip(),
        "tags": "story",
        "hitsPerPage": hits_per_page,
    }

    logger.info(f"Searching HackerNews for '{query}' (hitsPerPage={hits_per_page})")

    try:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT,
            headers={"User-Agent": USER_AGENT},
        ) as client:
            response = await client.get(HN_ALGOLIA_URL, params=params)
            response.raise_for_status()

        data = response.json()
        hits = data.get("hits", [])

        stories: list[HNStory] = []
        for hit in hits:
            title = hit.get("title", "").strip()
            # url may be None for "Ask HN" / "Show HN" text posts
            url = hit.get("url") or ""
            points = hit.get("points") or 0
            num_comments = hit.get("num_comments") or 0
            author = hit.get("author", "")
            object_id = hit.get("objectID", "")

            # Build HN discussion URL as fallback when story has no external URL
            if not url and object_id:
                url = f"https://news.ycombinator.com/item?id={object_id}"

            if not title:
                continue

            # Filter by minimum points for relevance
            if points < min_points:
                continue

            stories.append(
                HNStory(
                    title=title,
                    url=url,
                    points=points,
                    num_comments=num_comments,
                    author=author,
                    objectID=object_id,
                )
            )

        logger.info(
            f"HackerNews search for '{query}': "
            f"{len(stories)} stories (filtered from {len(hits)} hits, "
            f"min_points={min_points})"
        )
        return stories

    except httpx.HTTPStatusError as e:
        logger.error(
            f"HackerNews Algolia HTTP error (status {e.response.status_code}): {e}"
        )
        return []
    except httpx.RequestError as e:
        logger.error(f"HackerNews Algolia request error: {e}")
        return []
    except (ValueError, KeyError) as e:
        logger.error(f"HackerNews Algolia response parsing error: {e}")
        return []
    except Exception as e:
        logger.error(f"Unexpected error in search_hn for '{query}': {e}")
        return []


class HNService:
    """
    HackerNews Algolia search service with singleton pattern.

    Wraps the search_hn function for consistency with other services
    in the application.
    """

    def __init__(
        self,
        default_hits_per_page: int = 10,
        default_min_points: int = MIN_POINTS,
    ) -> None:
        """
        Initialize the HackerNews service.

        Args:
            default_hits_per_page: Default number of results to fetch.
            default_min_points: Default minimum points filter.
        """
        self._default_hits_per_page = default_hits_per_page
        self._default_min_points = default_min_points

    @property
    def default_hits_per_page(self) -> int:
        """Get the configured default hits per page."""
        return self._default_hits_per_page

    @property
    def default_min_points(self) -> int:
        """Get the configured default minimum points threshold."""
        return self._default_min_points

    async def search(
        self,
        query: str,
        hits_per_page: int | None = None,
        min_points: int | None = None,
    ) -> list[HNStory]:
        """
        Search HackerNews stories via the Algolia API.

        Args:
            query: Search query string.
            hits_per_page: Override default hits per page.
            min_points: Override default minimum points filter.

        Returns:
            List of HNStory objects.
        """
        return await search_hn(
            query=query,
            hits_per_page=hits_per_page or self._default_hits_per_page,
            min_points=min_points if min_points is not None else self._default_min_points,
        )


# Module-level singleton instance
hn_service = HNService()
