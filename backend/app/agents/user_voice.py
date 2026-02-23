"""
User Voice Agent - HackerNews + Reddit Data Collection.

Research agent that collects relevant discussions about a startup idea from
both HackerNews (via Algolia API) and Reddit (via RSS feeds across
startups/SaaS/Entrepreneur subreddits).

Generates search keywords from the idea's problem and solution fields, queries
both sources, and returns combined results.

Part of the 4-agent research pipeline:
  1. Competitor Scout  (parallel)
  2. Market Analyst    (parallel)
  3. User Voice        (parallel)  <-- this module
  4. Scorer            (waits for 1-3)
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field

from app.models.idea import ContextData
from app.services.hn_service import HNStory, hn_service
from app.services.reddit_service import RedditPost, reddit_service

logger = logging.getLogger(__name__)

# Maximum number of search keywords to generate
MAX_KEYWORDS = 3

# HN search parameters
HN_HITS_PER_PAGE = 15  # Fetch more to have a good pool after filtering
HN_MIN_POINTS = 10  # Minimum points for relevance


@dataclass
class HNDiscussion:
    """A relevant HackerNews discussion about the startup idea."""

    title: str
    url: str
    points: int
    num_comments: int
    source: str = "HackerNews"

    def to_dict(self) -> dict[str, str | int]:
        """Convert to dictionary for JSON serialization."""
        return {
            "title": self.title,
            "url": self.url,
            "points": self.points,
            "num_comments": self.num_comments,
            "source": self.source,
        }


@dataclass
class UserVoiceHNResult:
    """Result of HackerNews data collection for User Voice agent."""

    discussions: list[HNDiscussion] = field(default_factory=list)
    keywords_used: list[str] = field(default_factory=list)
    total_found: int = 0

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "discussions": [d.to_dict() for d in self.discussions],
            "keywords_used": self.keywords_used,
            "total_found": self.total_found,
        }


def generate_hn_keywords(context: ContextData) -> list[str]:
    """
    Generate search keywords for HackerNews from the idea context.

    Extracts meaningful keywords from the problem and solution fields,
    combining them with industry context when available. Produces 2-3
    short, focused keywords suitable for the HN Algolia search API.

    Args:
        context: Structured context extracted from the startup idea.

    Returns:
        List of 2-3 search keyword strings.
    """
    keywords: list[str] = []

    # Keyword 1: Problem-focused
    if context.problem:
        kw = context.problem.strip()
        # Keep it concise - truncate if too long for a search query
        if len(kw) > 80:
            # Take the first meaningful clause
            for sep in [",", ".", ";", " - "]:
                if sep in kw[:80]:
                    kw = kw[: kw.index(sep)].strip()
                    break
            else:
                kw = kw[:80].strip()
        keywords.append(kw)

    # Keyword 2: Solution-focused
    if context.solution:
        kw = context.solution.strip()
        if len(kw) > 80:
            for sep in [",", ".", ";", " - "]:
                if sep in kw[:80]:
                    kw = kw[: kw.index(sep)].strip()
                    break
            else:
                kw = kw[:80].strip()
        # Avoid duplicate with problem keyword
        if not keywords or kw.lower() != keywords[0].lower():
            keywords.append(kw)

    # Keyword 3: Industry + problem/solution combo
    if context.industry:
        if context.problem:
            combo = f"{context.industry} {context.problem.split(',')[0].split('.')[0].strip()}"
        elif context.solution:
            combo = f"{context.industry} {context.solution.split(',')[0].split('.')[0].strip()}"
        else:
            combo = f"{context.industry} startup"

        # Truncate combo if too long
        if len(combo) > 80:
            combo = combo[:80].strip()

        # Only add if meaningfully different
        if not any(combo.lower() == k.lower() for k in keywords):
            keywords.append(combo)

    # Fallback: if we have fewer than 2 keywords
    if len(keywords) < 2:
        parts = [
            p
            for p in [
                context.problem,
                context.solution,
                context.industry,
            ]
            if p
        ]
        if parts:
            fallback = " ".join(p.split(",")[0].split(".")[0].strip() for p in parts)
            if len(fallback) > 80:
                fallback = fallback[:80].strip()
            if not any(fallback.lower() == k.lower() for k in keywords):
                keywords.append(fallback)

    # Still not enough? Use problem or solution directly
    if not keywords:
        if context.problem:
            keywords.append(context.problem[:80].strip())
        elif context.solution:
            keywords.append(context.solution[:80].strip())
        else:
            # Last resort: use industry or a generic startup keyword
            keywords.append(context.industry or "startup idea validation")

    # Cap at MAX_KEYWORDS
    keywords = keywords[:MAX_KEYWORDS]

    logger.info(f"Generated {len(keywords)} HN search keywords: {keywords}")
    return keywords


async def collect_hn_discussions(
    context: ContextData,
    hits_per_page: int = HN_HITS_PER_PAGE,
    min_points: int = HN_MIN_POINTS,
) -> UserVoiceHNResult:
    """
    Collect relevant HackerNews discussions for the User Voice agent.

    Generates search keywords from the idea context, queries the HN Algolia API
    for each keyword, deduplicates results by URL, and returns stories with 10+
    points sorted by relevance (points descending).

    Args:
        context: Structured context extracted from the startup idea.
        hits_per_page: Max results per keyword search (default 15).
        min_points: Minimum points threshold for stories (default 10).

    Returns:
        UserVoiceHNResult with deduplicated, sorted HN discussions.
    """
    keywords = generate_hn_keywords(context)

    if not keywords:
        logger.warning("No keywords generated for HN search")
        return UserVoiceHNResult(keywords_used=[], total_found=0)

    # Search HN for each keyword in parallel
    search_tasks = [
        hn_service.search(
            query=kw,
            hits_per_page=hits_per_page,
            min_points=min_points,
        )
        for kw in keywords
    ]

    results: list[list[HNStory]] = await asyncio.gather(
        *search_tasks, return_exceptions=True
    )

    # Collect all stories, deduplicating by URL
    seen_urls: set[str] = set()
    all_discussions: list[HNDiscussion] = []

    for i, result in enumerate(results):
        if isinstance(result, Exception):
            logger.error(
                f"HN search error for keyword '{keywords[i]}': {result}"
            )
            continue

        for story in result:
            # Deduplicate by URL (or objectID as fallback)
            dedup_key = story.url or story.objectID
            if dedup_key in seen_urls:
                continue
            seen_urls.add(dedup_key)

            all_discussions.append(
                HNDiscussion(
                    title=story.title,
                    url=story.url,
                    points=story.points,
                    num_comments=story.num_comments,
                    source="HackerNews",
                )
            )

    # Sort by points descending (most popular first)
    all_discussions.sort(key=lambda d: d.points, reverse=True)

    total_found = len(all_discussions)

    logger.info(
        f"User Voice HN collection: {total_found} discussions "
        f"from {len(keywords)} keywords"
    )

    return UserVoiceHNResult(
        discussions=all_discussions,
        keywords_used=keywords,
        total_found=total_found,
    )


# ---------------------------------------------------------------------------
# Reddit Data Collection
# ---------------------------------------------------------------------------

# Target number of Reddit discussions to collect
REDDIT_TARGET_DISCUSSIONS = 20
# Maximum Reddit search queries to generate
REDDIT_MAX_QUERIES = 4


@dataclass
class RedditDiscussion:
    """A relevant Reddit discussion about the startup idea."""

    source: str  # e.g. "Reddit r/startups"
    title: str
    url: str
    summary: str

    def to_dict(self) -> dict[str, str]:
        """Convert to dictionary for JSON serialization."""
        return {
            "source": self.source,
            "title": self.title,
            "url": self.url,
            "summary": self.summary,
        }


@dataclass
class UserVoiceRedditResult:
    """Result of Reddit data collection for User Voice agent."""

    discussions: list[RedditDiscussion] = field(default_factory=list)
    queries_used: list[str] = field(default_factory=list)
    total_raw_results: int = 0

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "discussions": [d.to_dict() for d in self.discussions],
            "queries_used": self.queries_used,
            "total_raw_results": self.total_raw_results,
            "total_items": len(self.discussions),
        }


def generate_reddit_queries(context: ContextData) -> list[str]:
    """
    Generate search queries for Reddit user voice research.

    Creates 2-4 targeted search queries based on the idea's problem,
    solution, industry, and customer type. Queries are optimized for
    finding real user discussions about the problem domain on Reddit.

    Args:
        context: Structured context extracted from the startup idea.

    Returns:
        List of 2-4 Reddit search query strings.
    """
    queries: list[str] = []

    problem = (context.problem or "").strip()
    solution = (context.solution or "").strip()
    industry = (context.industry or "").strip()
    customer_type = context.customer_type or ""

    # Map customer_type to readable labels
    customer_labels = {
        "b2b": "business",
        "b2c": "consumer",
        "both": "",
    }
    customer_label = customer_labels.get(customer_type, "")

    # --- Query 1: Problem-focused ---
    if problem:
        problem_short = _truncate(problem, 80)
        queries.append(problem_short)

    # --- Query 2: Solution-focused ---
    if solution:
        solution_short = _truncate(solution, 80)
        q2 = f"{solution_short} experience"
        if not any(q2.lower() == q.lower() for q in queries):
            queries.append(q2)

    # --- Query 3: Industry + problem/solution combination ---
    if industry:
        if problem:
            problem_short = _truncate(problem, 60)
            q3 = f"{industry.lower()} {problem_short}"
        elif solution:
            solution_short = _truncate(solution, 60)
            q3 = f"{industry.lower()} {solution_short}"
        else:
            q3 = f"{industry.lower()} startup"

        if not any(q3.lower() == q.lower() for q in queries):
            queries.append(q3)

    # --- Query 4: Customer-type focused ---
    if customer_label and (problem or solution):
        focus = _truncate(problem or solution, 60)
        q4 = f"{focus} for {customer_label}"
        if not any(q4.lower() == q.lower() for q in queries):
            queries.append(q4)

    # --- Fallback: ensure at least 2 queries ---
    if len(queries) < 2:
        parts = [p for p in [problem, solution, industry] if p]
        if parts:
            fallback = " ".join(parts[:2]) + " startup"
            if not any(fallback.lower() == q.lower() for q in queries):
                queries.append(fallback)

        if len(queries) < 2:
            generic_parts = [
                p for p in [
                    problem or solution or "startup",
                    industry or "technology",
                ] if p
            ]
            generic = " ".join(generic_parts) + " pain points"
            if not any(generic.lower() == q.lower() for q in queries):
                queries.append(generic)

    # Cap at REDDIT_MAX_QUERIES
    queries = queries[:REDDIT_MAX_QUERIES]

    logger.info(
        f"Generated {len(queries)} Reddit search queries: {queries}"
    )
    return queries


async def collect_reddit_discussions(
    context: ContextData,
    target_count: int = REDDIT_TARGET_DISCUSSIONS,
) -> UserVoiceRedditResult:
    """
    Collect relevant Reddit discussions for the User Voice agent.

    Generates search keywords from the idea context, searches Reddit RSS
    feeds across startups/SaaS/Entrepreneur subreddits for each keyword,
    deduplicates results by URL, and returns 10-20 discussions with title,
    url, summary, and source.

    Args:
        context: Structured context extracted from the startup idea.
        target_count: Target number of discussions to collect (default 20).

    Returns:
        UserVoiceRedditResult with deduplicated Reddit discussions.
    """
    queries = generate_reddit_queries(context)

    if not queries:
        logger.warning("No queries generated for Reddit search")
        return UserVoiceRedditResult(queries_used=[], total_raw_results=0)

    # Search Reddit for each query sequentially
    # (Reddit RSS can be rate-limited, so sequential is safer)
    all_posts: list[RedditPost] = []
    for query in queries:
        try:
            posts = await reddit_service.search(query=query)
            all_posts.extend(posts)
            logger.info(
                f"Reddit search '{query}': {len(posts)} results"
            )
        except Exception as e:
            logger.error(
                f"Error searching Reddit for '{query}': {e}"
            )

    total_raw = len(all_posts)

    # Deduplicate by URL
    seen_urls: set[str] = set()
    unique_posts: list[RedditPost] = []
    for post in all_posts:
        if post.link not in seen_urls:
            seen_urls.add(post.link)
            unique_posts.append(post)

    # Sort by content richness: prefer posts with longer summaries
    unique_posts.sort(key=lambda p: len(p.summary), reverse=True)

    # Take up to target_count
    selected = unique_posts[:target_count]

    # Convert to RedditDiscussion items
    discussions: list[RedditDiscussion] = []
    for post in selected:
        source = f"Reddit r/{post.subreddit}" if post.subreddit else "Reddit"
        discussions.append(
            RedditDiscussion(
                source=source,
                title=post.title,
                url=post.link,
                summary=post.summary if post.summary else "(no summary available)",
            )
        )

    logger.info(
        f"User Voice Reddit collection: "
        f"{len(discussions)} items selected from {total_raw} raw results "
        f"({len(unique_posts)} unique)"
    )

    return UserVoiceRedditResult(
        discussions=discussions,
        queries_used=queries,
        total_raw_results=total_raw,
    )


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _truncate(text: str, max_len: int) -> str:
    """Truncate text to max_len characters, appending '...' if truncated."""
    text = text.strip()
    if len(text) <= max_len:
        return text
    return text[:max_len].rsplit(" ", 1)[0] + "..."
