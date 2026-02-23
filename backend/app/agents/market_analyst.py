"""
Market Analyst Research Agent.

Generates search queries targeting market size (TAM), growth rates (CAGR),
and market trends for the given industry. Then executes searches via DuckDuckGo
(web + news) and synthesizes findings using Claude.

Part of the 4-agent research pipeline:
  1. Competitor Scout  (parallel)
  2. Market Analyst    (parallel)  <-- this module
  3. User Voice        (parallel)
  4. Scorer            (waits for 1-3)
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field

from app.models.idea import ContextData
from app.services.llm_service import LLMServiceError, llm_service
from app.services.search_service import NewsResult, SearchResult, search_service

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Data classes for search query results
# ---------------------------------------------------------------------------

@dataclass
class MarketSearchQueries:
    """Collection of generated search queries for market research."""

    web_queries: list[str] = field(default_factory=list)
    news_queries: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "web_queries": self.web_queries,
            "news_queries": self.news_queries,
            "total_queries": len(self.web_queries) + len(self.news_queries),
        }


@dataclass
class MarketData:
    """Synthesized market analysis data."""

    tam: str = ""
    sam: str = ""
    som: str = ""
    stage: str = "emerging"  # growing | emerging | mature
    cagr: str = ""
    sources: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "tam": self.tam,
            "sam": self.sam,
            "som": self.som,
            "stage": self.stage,
            "cagr": self.cagr,
            "sources": self.sources,
        }


# ---------------------------------------------------------------------------
# Market Analyst Agent
# ---------------------------------------------------------------------------

class MarketAnalyst:
    """
    Market Analyst research agent.

    Generates targeted search queries for market intelligence and executes
    them via DuckDuckGo web + news search. Optionally synthesizes the
    results using Claude to produce structured MarketData.
    """

    def generate_search_queries(self, context: ContextData) -> MarketSearchQueries:
        """
        Generate search queries targeting market size, growth, and trends.

        Uses the extracted idea context (industry, problem, solution, geography,
        customer_type) to form specific, data-oriented search queries.

        Args:
            context: Structured context extracted from the startup idea.

        Returns:
            MarketSearchQueries with separate web and news query lists.
        """
        industry = context.industry or "technology"
        problem = context.problem or ""
        solution = context.solution or ""
        geography = context.geography or ""
        customer_type = context.customer_type or ""

        # Build descriptive terms for more targeted queries
        industry_lower = industry.lower()

        # Determine geographic qualifier
        geo_qualifier = ""
        if geography:
            geo_lower = geography.lower()
            if "russia" in geo_lower or "cis" in geo_lower or "россия" in geo_lower:
                geo_qualifier = "Russia CIS"
            elif "global" in geo_lower or "глобально" in geo_lower:
                geo_qualifier = "global"
            elif geography.strip():
                geo_qualifier = geography.strip()

        # Determine customer segment qualifier
        segment_qualifier = ""
        if customer_type == "b2b":
            segment_qualifier = "B2B"
        elif customer_type == "b2c":
            segment_qualifier = "B2C"
        elif customer_type == "both":
            segment_qualifier = ""

        # --- Web search queries (TAM, CAGR, market trends, sizing) ---
        web_queries: list[str] = []

        # Core market sizing queries
        web_queries.append(f"{industry} market size TAM 2024 2025")
        web_queries.append(f"{industry} CAGR forecast 2025 2030")
        web_queries.append(f"{industry} market trends {_current_year()}")

        # SAM/SOM estimation queries
        if segment_qualifier:
            web_queries.append(
                f"{industry} {segment_qualifier} market size revenue"
            )
        else:
            web_queries.append(f"{industry} addressable market size revenue")

        # Problem-specific market queries
        if problem:
            problem_short = _truncate(problem, 60)
            web_queries.append(f"{problem_short} market opportunity")
            web_queries.append(f"{problem_short} market trends {_current_year()}")

        # Solution-specific market queries
        if solution:
            solution_short = _truncate(solution, 60)
            web_queries.append(f"{solution_short} market size growth")

        # Geographic-specific queries
        if geo_qualifier and geo_qualifier != "global":
            web_queries.append(f"{industry} market size {geo_qualifier}")

        # Industry reports and research
        web_queries.append(f"{industry} industry report market research")

        # --- News search queries (recent trends and developments) ---
        news_queries: list[str] = []

        news_queries.append(f"{industry} market growth")
        news_queries.append(f"{industry} industry trends")
        news_queries.append(f"{industry} funding investment")

        if problem:
            problem_short = _truncate(problem, 50)
            news_queries.append(f"{problem_short} market")

        if geo_qualifier and geo_qualifier != "global":
            news_queries.append(f"{industry} market {geo_qualifier}")

        # Deduplicate while preserving order
        web_queries = _deduplicate(web_queries)
        news_queries = _deduplicate(news_queries)

        logger.info(
            f"Generated market search queries: "
            f"{len(web_queries)} web + {len(news_queries)} news "
            f"(industry={industry})"
        )

        return MarketSearchQueries(
            web_queries=web_queries,
            news_queries=news_queries,
        )

    async def search(
        self, context: ContextData
    ) -> dict:
        """
        Execute full market research: generate queries, search, and return raw results.

        Args:
            context: Structured context from idea analysis.

        Returns:
            Dictionary with queries, web_results, and news_results.
        """
        queries = self.generate_search_queries(context)

        # Execute web searches
        web_results: list[SearchResult] = []
        for query in queries.web_queries:
            results = await search_service.web_search(query=query, max_results=10)
            web_results.extend(results)
            logger.debug(f"Web search '{query}': {len(results)} results")

        # Execute news searches
        news_results: list[NewsResult] = []
        for query in queries.news_queries:
            results = await search_service.news_search(query=query, max_results=5)
            news_results.extend(results)
            logger.debug(f"News search '{query}': {len(results)} results")

        logger.info(
            f"Market research complete: "
            f"{len(web_results)} web results, {len(news_results)} news results"
        )

        return {
            "queries": queries.to_dict(),
            "web_results": [r.to_dict() for r in web_results],
            "news_results": [r.to_dict() for r in news_results],
        }

    async def analyze(self, context: ContextData) -> MarketData:
        """
        Full market analysis: search + LLM synthesis.

        Generates queries, executes searches, then uses Claude to synthesize
        the results into structured MarketData (TAM, SAM, SOM, CAGR, stage).

        Args:
            context: Structured context from idea analysis.

        Returns:
            MarketData with synthesized market intelligence.

        Raises:
            LLMServiceError: If Claude API call fails.
        """
        # Step 1: Execute searches
        raw = await self.search(context)

        # Step 2: Prepare search results summary for LLM
        web_summary = _format_search_results(raw["web_results"], max_items=30)
        news_summary = _format_news_results(raw["news_results"], max_items=15)

        industry = context.industry or "technology"
        problem = context.problem or "unspecified problem"

        system_prompt = (
            "You are a market research analyst. Based on web search results "
            "and recent news, synthesize market data for a startup idea.\n\n"
            "Respond with a JSON object containing:\n"
            '- "tam": Total Addressable Market size as a string (e.g., "$4.7B")\n'
            '- "sam": Serviceable Addressable Market as a string (e.g., "$840M")\n'
            '- "som": Serviceable Obtainable Market as a string (e.g., "$50M")\n'
            '- "stage": Market stage - one of "growing", "emerging", "mature"\n'
            '- "cagr": Compound Annual Growth Rate as a string (e.g., "12.5%")\n'
            '- "sources": Array of source URLs (up to 5 most relevant)\n\n'
            "Base your estimates on real data from the search results. "
            "If exact numbers aren't available, provide reasonable estimates "
            "with appropriate qualifiers. Use USD for all monetary values."
        )

        user_message = (
            f"Industry: {industry}\n"
            f"Problem: {problem}\n"
            f"Solution: {context.solution or 'not specified'}\n"
            f"Customer type: {context.customer_type or 'not specified'}\n"
            f"Geography: {context.geography or 'global'}\n\n"
            f"=== Web Search Results ===\n{web_summary}\n\n"
            f"=== Recent News ===\n{news_summary}"
        )

        try:
            response_text = await llm_service.call_with_json(
                system_prompt=system_prompt,
                user_message=user_message,
                max_tokens=2048,
            )

            data = json.loads(response_text)

            return MarketData(
                tam=data.get("tam", "N/A"),
                sam=data.get("sam", "N/A"),
                som=data.get("som", "N/A"),
                stage=data.get("stage", "emerging"),
                cagr=data.get("cagr", "N/A"),
                sources=data.get("sources", [])[:5],
            )

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse LLM market analysis response: {e}")
            raise LLMServiceError(
                f"Failed to parse market analysis response: {e}"
            ) from e
        except LLMServiceError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error in market analysis: {e}")
            raise LLMServiceError(
                f"Unexpected error in market analysis: {e}"
            ) from e


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

market_analyst = MarketAnalyst()


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------

def _current_year() -> str:
    """Return the current year as a string."""
    from datetime import datetime
    return str(datetime.now().year)


def _truncate(text: str, max_len: int) -> str:
    """Truncate text to max_len characters, appending '...' if truncated."""
    text = text.strip()
    if len(text) <= max_len:
        return text
    return text[:max_len].rsplit(" ", 1)[0] + "..."


def _deduplicate(items: list[str]) -> list[str]:
    """Remove duplicate strings while preserving order."""
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        normalized = item.strip().lower()
        if normalized not in seen:
            seen.add(normalized)
            result.append(item)
    return result


def _format_search_results(results: list[dict], max_items: int = 30) -> str:
    """Format web search results into a text summary for LLM consumption."""
    if not results:
        return "No web search results found."

    lines: list[str] = []
    for i, r in enumerate(results[:max_items], 1):
        title = r.get("title", "")
        url = r.get("url", "")
        snippet = r.get("snippet", "")
        lines.append(f"{i}. {title}\n   URL: {url}\n   {snippet}")

    return "\n\n".join(lines)


def _format_news_results(results: list[dict], max_items: int = 15) -> str:
    """Format news search results into a text summary for LLM consumption."""
    if not results:
        return "No recent news found."

    lines: list[str] = []
    for i, r in enumerate(results[:max_items], 1):
        title = r.get("title", "")
        url = r.get("url", "")
        snippet = r.get("snippet", "")
        source = r.get("source", "")
        date = r.get("date", "")
        meta = f" ({source}, {date})" if source or date else ""
        lines.append(f"{i}. {title}{meta}\n   URL: {url}\n   {snippet}")

    return "\n\n".join(lines)
