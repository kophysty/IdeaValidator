"""
User Voice Agent - HackerNews + Reddit Data Collection + Claude Synthesis.

Research agent that collects relevant discussions about a startup idea from
both HackerNews (via Algolia API) and Reddit (via RSS feeds across
startups/SaaS/Entrepreneur subreddits), then uses Claude to synthesize
pain points, opportunities, sentiment, and summaries.

Generates search keywords from the idea's problem and solution fields, queries
both sources, sends combined results to Claude for analysis, and returns
UserVoiceData.

Part of the 4-agent research pipeline:
  1. Competitor Scout  (parallel)
  2. Market Analyst    (parallel)
  3. User Voice        (parallel)  <-- this module
  4. Scorer            (waits for 1-3)
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field

from app.models.idea import ContextData
from app.models.report import UserVoiceData, UserVoiceItem
from app.services.hn_service import HNStory, hn_service
from app.services.llm_service import llm_service, LLMServiceError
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

    # Search Reddit for all queries in parallel for performance
    # Reddit RSS is separate from DuckDuckGo and doesn't need rate limiting
    search_tasks = [reddit_service.search(query=q) for q in queries]
    results_list = await asyncio.gather(*search_tasks, return_exceptions=True)

    all_posts: list[RedditPost] = []
    for i, result in enumerate(results_list):
        if isinstance(result, Exception):
            logger.error(
                f"Error searching Reddit for '{queries[i]}': {result}"
            )
        else:
            all_posts.extend(result)
            logger.info(
                f"Reddit search '{queries[i]}': {len(result)} results"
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


# ---------------------------------------------------------------------------
# Claude Synthesis
# ---------------------------------------------------------------------------

# System prompt for User Voice Claude synthesis
USER_VOICE_SYNTHESIS_PROMPT = """\
Ты — аналитик пользовательского голоса для стартапов. Ты получаешь список \
обсуждений с HackerNews и Reddit, связанных со стартап-идеей, и должен \
извлечь из них ценные инсайты.

## Твоя задача

1. **Для КАЖДОГО обсуждения** (discussion):
   - Определи тональность (sentiment): "positive", "negative" или "neutral"
   - Напиши краткое описание (summary) на РУССКОМ языке (1-2 предложения), \
     описывающее суть обсуждения и его релевантность к идее стартапа.

2. **Извлеки 3-5 болевых точек (pain_points)** — конкретные проблемы, \
   которые пользователи описывают в обсуждениях. На РУССКОМ языке. \
   Каждая боль должна быть конкретной и основанной на реальных обсуждениях.

3. **Извлеки 2-3 возможности (opportunities)** — потенциальные возможности \
   для стартапа, которые следуют из анализа обсуждений. На РУССКОМ языке. \
   Каждая возможность должна быть конкретной и действенной.

## Правила

- Все тексты (summary, pain_points, opportunities) ОБЯЗАТЕЛЬНО на русском языке
- summary должен быть кратким (1-2 предложения) и информативным
- pain_points — от 3 до 5 штук
- opportunities — от 2 до 3 штук
- sentiment СТРОГО один из: "positive", "negative", "neutral"
- Если обсуждение не релевантно идее, всё равно опиши его кратко и поставь "neutral"

## Формат ответа (СТРОГО JSON)

{
  "discussions": [
    {
      "index": 0,
      "sentiment": "positive" | "negative" | "neutral",
      "summary": "Краткое описание обсуждения на русском"
    }
  ],
  "pain_points": [
    "Болевая точка 1 на русском",
    "Болевая точка 2 на русском"
  ],
  "opportunities": [
    "Возможность 1 на русском",
    "Возможность 2 на русском"
  ]
}
"""


async def synthesize_user_voice(
    context: ContextData,
    hn_result: UserVoiceHNResult,
    reddit_result: UserVoiceRedditResult,
) -> UserVoiceData:
    """
    Send collected HN and Reddit discussions to Claude for synthesis.

    Combines all discussions, sends to Claude to extract:
    - Sentiment per discussion (positive/negative/neutral)
    - Brief Russian summary per discussion
    - 3-5 pain points in Russian
    - 2-3 opportunities in Russian

    Args:
        context: Structured context extracted from the startup idea.
        hn_result: Collected HackerNews discussions.
        reddit_result: Collected Reddit discussions.

    Returns:
        UserVoiceData with items (incl. sentiment + summary), pain_points,
        and opportunities.

    Raises:
        LLMServiceError: If Claude API call fails.
    """
    # Build combined list of discussions for Claude
    combined_discussions: list[dict] = []

    # Add HN discussions
    for disc in hn_result.discussions:
        combined_discussions.append({
            "source": "HackerNews",
            "title": disc.title,
            "url": disc.url,
            "points": disc.points,
            "num_comments": disc.num_comments,
        })

    # Add Reddit discussions
    for disc in reddit_result.discussions:
        combined_discussions.append({
            "source": disc.source,
            "title": disc.title,
            "url": disc.url,
            "summary_snippet": disc.summary[:300] if disc.summary else "",
        })

    # Limit to a reasonable number for Claude (avoid huge prompts)
    max_discussions = 20
    combined_discussions = combined_discussions[:max_discussions]

    if not combined_discussions:
        logger.warning("No discussions to synthesize, returning empty UserVoiceData")
        return UserVoiceData(
            items=[],
            pain_points=["Недостаточно данных для анализа болевых точек"],
            opportunities=["Недостаточно данных для выявления возможностей"],
        )

    # Build context summary for the prompt
    context_parts = []
    if context.problem:
        context_parts.append(f"Проблема: {context.problem}")
    if context.solution:
        context_parts.append(f"Решение: {context.solution}")
    if context.industry:
        context_parts.append(f"Отрасль: {context.industry}")
    if context.customer_type:
        ct_labels = {"b2b": "B2B", "b2c": "B2C", "both": "B2B и B2C"}
        context_parts.append(
            f"Тип клиента: {ct_labels.get(context.customer_type, context.customer_type)}"
        )
    if context.geography:
        context_parts.append(f"География: {context.geography}")
    context_summary = "\n".join(context_parts) if context_parts else "Стартап-идея без детального контекста"

    # Format discussions list for the prompt
    formatted_discussions = []
    for i, disc in enumerate(combined_discussions):
        parts = [f"[{i}] Источник: {disc['source']}", f"    Заголовок: {disc['title']}"]
        if disc.get("url"):
            parts.append(f"    URL: {disc['url']}")
        if disc.get("points"):
            parts.append(f"    Очки: {disc['points']}, Комментарии: {disc.get('num_comments', 0)}")
        if disc.get("summary_snippet"):
            parts.append(f"    Отрывок: {disc['summary_snippet']}")
        formatted_discussions.append("\n".join(parts))

    discussions_text = "\n\n".join(formatted_discussions)

    user_message = f"""Проанализируй следующие обсуждения с Reddit и HackerNews для этой стартап-идеи.

## Контекст стартап-идеи
{context_summary}

## Обсуждения ({len(combined_discussions)} шт.)
{discussions_text}

Для каждого обсуждения определи тональность и напиши краткое описание на русском. \
Затем извлеки 3-5 болевых точек и 2-3 возможности. Ответ СТРОГО в JSON."""

    logger.info(
        f"Sending {len(combined_discussions)} discussions to Claude for synthesis"
    )

    try:
        response_text = await llm_service.call_with_json(
            system_prompt=USER_VOICE_SYNTHESIS_PROMPT,
            user_message=user_message,
            max_tokens=3000,
            temperature=0.3,
        )

        # Parse JSON response, strip potential markdown wrappers
        cleaned = response_text.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        data = json.loads(cleaned)

        # Build UserVoiceItem list from Claude's enriched discussions
        items: list[UserVoiceItem] = []
        claude_discussions = data.get("discussions", [])

        for claude_disc in claude_discussions:
            idx = claude_disc.get("index", -1)
            if idx < 0 or idx >= len(combined_discussions):
                continue

            original = combined_discussions[idx]
            sentiment_raw = claude_disc.get("sentiment", "neutral")
            # Validate sentiment value
            if sentiment_raw not in ("positive", "negative", "neutral"):
                sentiment_raw = "neutral"

            summary = claude_disc.get("summary", "")
            if not summary:
                summary = original.get("title", "Нет описания")

            items.append(
                UserVoiceItem(
                    source=original["source"],
                    title=original["title"],
                    url=original.get("url", ""),
                    summary=summary,
                    sentiment=sentiment_raw,
                )
            )

        # If Claude didn't return discussions for all items, add remaining with defaults
        processed_indices = {d.get("index", -1) for d in claude_discussions}
        for i, disc in enumerate(combined_discussions):
            if i not in processed_indices:
                items.append(
                    UserVoiceItem(
                        source=disc["source"],
                        title=disc["title"],
                        url=disc.get("url", ""),
                        summary=disc.get("summary_snippet", disc["title"])[:200],
                        sentiment="neutral",
                    )
                )

        # Extract pain points (3-5)
        raw_pain_points = data.get("pain_points", [])
        pain_points = [str(p) for p in raw_pain_points[:5]]
        if len(pain_points) < 3:
            # Ensure minimum 3 pain points
            defaults = [
                "Текущие решения слишком сложны для пользователей",
                "Высокая стоимость существующих инструментов",
                "Недостаточная автоматизация процессов",
            ]
            for default in defaults:
                if len(pain_points) >= 3:
                    break
                if default not in pain_points:
                    pain_points.append(default)

        # Extract opportunities (2-3)
        raw_opportunities = data.get("opportunities", [])
        opportunities = [str(o) for o in raw_opportunities[:3]]
        if len(opportunities) < 2:
            defaults = [
                "Растущий спрос на более простые решения",
                "Недостаточно обслуживаемый сегмент рынка",
            ]
            for default in defaults:
                if len(opportunities) >= 2:
                    break
                if default not in opportunities:
                    opportunities.append(default)

        logger.info(
            f"User Voice synthesis complete: {len(items)} items, "
            f"{len(pain_points)} pain points, {len(opportunities)} opportunities"
        )

        return UserVoiceData(
            items=items,
            pain_points=pain_points,
            opportunities=opportunities,
        )

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Claude JSON response: {e}")
        logger.debug(f"Raw response: {response_text[:500]}")
        # Return a minimal result on parse failure with whatever data we have
        fallback_items = []
        for disc in combined_discussions:
            fallback_items.append(
                UserVoiceItem(
                    source=disc["source"],
                    title=disc["title"],
                    url=disc.get("url", ""),
                    summary=disc.get("summary_snippet", disc["title"])[:200],
                    sentiment="neutral",
                )
            )
        return UserVoiceData(
            items=fallback_items,
            pain_points=["Не удалось проанализировать данные — повторите попытку"],
            opportunities=["Необходим повторный анализ"],
        )


# ---------------------------------------------------------------------------
# Full Research Pipeline
# ---------------------------------------------------------------------------

async def research(context: ContextData) -> UserVoiceData:
    """
    Run the full User Voice research pipeline.

    1. Collect HN discussions (parallel)
    2. Collect Reddit discussions (parallel)
    3. Send combined results to Claude for synthesis
    4. Return UserVoiceData with items, pain_points, opportunities

    Args:
        context: Structured context extracted from the startup idea.

    Returns:
        UserVoiceData with discussion items (sentiment + summary),
        pain_points (3-5), and opportunities (2-3).

    Raises:
        LLMServiceError: If Claude API is not configured or fails.
    """
    logger.info("Starting User Voice research pipeline")

    # Step 1 & 2: Collect HN and Reddit discussions in parallel
    hn_task = collect_hn_discussions(context)
    reddit_task = collect_reddit_discussions(context)

    results = await asyncio.gather(hn_task, reddit_task, return_exceptions=True)

    # Handle results, using empty defaults on errors
    hn_result: UserVoiceHNResult
    reddit_result: UserVoiceRedditResult

    if isinstance(results[0], Exception):
        logger.error(f"HN collection failed: {results[0]}")
        hn_result = UserVoiceHNResult()
    else:
        hn_result = results[0]

    if isinstance(results[1], Exception):
        logger.error(f"Reddit collection failed: {results[1]}")
        reddit_result = UserVoiceRedditResult()
    else:
        reddit_result = results[1]

    total_discussions = len(hn_result.discussions) + len(reddit_result.discussions)
    logger.info(
        f"Collected {total_discussions} total discussions "
        f"(HN: {len(hn_result.discussions)}, Reddit: {len(reddit_result.discussions)})"
    )

    if total_discussions == 0:
        logger.warning("No discussions collected, returning minimal UserVoiceData")
        return UserVoiceData(
            items=[],
            pain_points=["Не найдено обсуждений по данной теме"],
            opportunities=["Нишевая тема — возможность быть первопроходцем"],
        )

    # Step 3: Claude synthesis
    user_voice_data = await synthesize_user_voice(
        context=context,
        hn_result=hn_result,
        reddit_result=reddit_result,
    )

    logger.info(
        f"User Voice research complete: {len(user_voice_data.items)} items, "
        f"{len(user_voice_data.pain_points)} pain points, "
        f"{len(user_voice_data.opportunities)} opportunities"
    )

    return user_voice_data
