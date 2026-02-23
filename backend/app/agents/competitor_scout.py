"""
Competitor Scout Agent.

Research agent that finds niche competitors for a startup idea.
Phase 1: Search query generation from structured context.
Phase 2: DuckDuckGo search execution and Claude synthesis.

Pipeline:
1. generate_search_queries(context) -> 2-3 English search queries
2. collect_search_results(context) -> 20-30 DuckDuckGo results
3. synthesize_competitors(context, results) -> Claude extracts 5-8 niche competitors
4. research(context) -> full pipeline returning CompetitorAnalysis
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field

from app.models.idea import ContextData
from app.models.report import Competitor, CompetitorAnalysis
from app.services.llm_service import llm_service, LLMServiceError
from app.services.search_service import search_service, SearchResult

logger = logging.getLogger(__name__)


@dataclass
class CompetitorSearchQueries:
    """Generated search queries for competitor research."""

    queries: list[str] = field(default_factory=list)
    context_used: dict[str, str | None] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "queries": self.queries,
            "context_used": self.context_used,
        }


def generate_search_queries(context: ContextData) -> CompetitorSearchQueries:
    """
    Generate 2-3 English search queries for finding niche competitors.

    Based on the idea's problem, solution, industry, and customer type,
    constructs targeted search queries that are optimized for discovering
    startup-level competitors rather than obvious tech giants
    (Google, Microsoft, etc.).

    Query templates used:
    - '{problem} alternatives' - finds tools solving the same problem
    - '{industry} startup tools' - finds industry-specific startups
    - 'best {solution} for {customer_type}' - finds solution-oriented competitors

    Args:
        context: Structured context extracted from the startup idea,
                 with fields: problem, solution, customer_type, industry, geography.

    Returns:
        CompetitorSearchQueries with 2-3 English search query strings
        and the context fields used for generation.
    """
    queries: list[str] = []
    context_used: dict[str, str | None] = {
        "problem": context.problem,
        "solution": context.solution,
        "customer_type": context.customer_type,
        "industry": context.industry,
        "geography": context.geography,
    }

    # Map customer_type values to human-readable labels for queries
    customer_type_labels = {
        "b2b": "businesses",
        "b2c": "consumers",
        "both": "businesses and consumers",
    }
    customer_label = customer_type_labels.get(
        context.customer_type or "", ""
    )

    # --- Query 1: Problem-focused ('{problem} alternatives' or '{problem} solutions') ---
    if context.problem:
        query1 = f"{context.problem} alternatives"
        # If we also know the industry, refine it
        if context.industry:
            query1 = f"{context.problem} {context.industry} alternatives"
        queries.append(query1)
    elif context.solution:
        # Fallback: use solution if problem is unknown
        query1 = f"{context.solution} competitors"
        if context.industry:
            query1 = f"{context.solution} {context.industry} competitors"
        queries.append(query1)

    # --- Query 2: Industry-focused ('{industry} startup tools/platforms') ---
    if context.industry:
        if customer_label:
            query2 = f"{context.industry} startup tools for {customer_label}"
        else:
            query2 = f"{context.industry} startup tools platforms"
        # Only add if meaningfully different from query 1
        if not queries or query2.lower() != queries[0].lower():
            queries.append(query2)

    # --- Query 3: Solution-focused ('best {solution} for {customer_type}') ---
    if context.solution:
        if customer_label:
            query3 = f"best {context.solution} for {customer_label}"
        elif context.industry:
            query3 = f"best {context.solution} for {context.industry}"
        else:
            query3 = f"best {context.solution} startup"
        # Only add if meaningfully different from existing queries
        if not any(query3.lower() == q.lower() for q in queries):
            queries.append(query3)

    # --- Fallback: ensure we have at least 2 queries ---
    if len(queries) < 2:
        # Build fallback queries from whatever context we have
        parts = [
            p for p in [
                context.problem,
                context.solution,
                context.industry,
            ] if p
        ]
        if parts:
            fallback = " ".join(parts) + " startup competitors"
            if not any(fallback.lower() == q.lower() for q in queries):
                queries.append(fallback)

    if len(queries) < 2:
        # Use a generic market landscape query
        generic_parts = [
            p for p in [
                context.problem or context.solution or "startup",
                context.industry or "technology",
            ] if p
        ]
        generic = " ".join(generic_parts) + " market landscape"
        if not any(generic.lower() == q.lower() for q in queries):
            queries.append(generic)

    if len(queries) < 2:
        # Absolute fallback: ensure minimum 2 queries
        fallback_queries = [
            "startup technology competitors landscape",
            "emerging startup tools alternatives",
        ]
        for fq in fallback_queries:
            if len(queries) >= 2:
                break
            if not any(fq.lower() == q.lower() for q in queries):
                queries.append(fq)

    # Cap at 2 queries maximum for performance (reduces DuckDuckGo rate limiting delays)
    queries = queries[:2]

    logger.info(
        f"Generated {len(queries)} competitor search queries: {queries}"
    )

    return CompetitorSearchQueries(
        queries=queries,
        context_used=context_used,
    )


# ---------------------------------------------------------------------------
# Phase 2: Search Execution & Claude Synthesis
# ---------------------------------------------------------------------------

async def collect_search_results(
    context: ContextData,
    max_results_per_query: int = 10,
) -> list[SearchResult]:
    """
    Run DuckDuckGo web searches using generated queries and collect results.

    Generates 2-3 search queries from context, runs each through DuckDuckGo,
    and deduplicates results by URL to return 20-30 unique results.

    Args:
        context: Structured context extracted from the startup idea.
        max_results_per_query: Maximum results per individual query (default 10).

    Returns:
        List of unique SearchResult objects (target: 20-30 results).
    """
    # Generate search queries
    query_result = generate_search_queries(context)
    queries = query_result.queries

    logger.info(
        f"Collecting search results for {len(queries)} queries: {queries}"
    )

    # Run searches sequentially (rate limiting built into search_service)
    all_results: list[SearchResult] = []
    seen_urls: set[str] = set()

    for query in queries:
        try:
            results = await search_service.web_search(
                query=query,
                max_results=max_results_per_query,
            )
            for result in results:
                # Deduplicate by URL
                url_key = result.url.rstrip("/").lower()
                if url_key not in seen_urls:
                    seen_urls.add(url_key)
                    all_results.append(result)
        except Exception as e:
            logger.warning(f"Search failed for query '{query}': {e}")
            continue

    logger.info(
        f"Collected {len(all_results)} unique search results "
        f"from {len(queries)} queries"
    )

    return all_results


async def synthesize_competitors(
    context: ContextData,
    search_results: list[SearchResult],
) -> CompetitorAnalysis:
    """
    Send search results to Claude for competitor extraction and analysis.

    Claude receives the startup context and collected search results,
    then extracts 5-8 niche competitors with detailed analysis.

    Args:
        context: Structured context extracted from the startup idea.
        search_results: List of DuckDuckGo search results to analyze.

    Returns:
        CompetitorAnalysis with competitors, opportunity, and positioning_summary.

    Raises:
        LLMServiceError: If Claude API call fails.
    """
    # Format search results for the prompt
    formatted_results = []
    for i, result in enumerate(search_results, 1):
        formatted_results.append(
            f"{i}. [{result.title}]({result.url})\n   {result.snippet}"
        )
    results_text = "\n".join(formatted_results)

    # Build context summary for the prompt
    context_parts = []
    if context.problem:
        context_parts.append(f"Problem: {context.problem}")
    if context.solution:
        context_parts.append(f"Solution: {context.solution}")
    if context.industry:
        context_parts.append(f"Industry: {context.industry}")
    if context.customer_type:
        context_parts.append(f"Customer type: {context.customer_type}")
    if context.geography:
        context_parts.append(f"Geography: {context.geography}")
    context_summary = "\n".join(context_parts) if context_parts else "General startup idea"

    system_prompt = """You are a competitive intelligence analyst for startups.
Your job is to analyze search results and extract information about niche competitors.

IMPORTANT RULES:
- Focus on NICHE competitors and startups, NOT obvious tech giants (Google, Microsoft, Amazon, Apple, Meta, etc.)
- Extract a MINIMUM of 5 competitors. If you can identify more (up to 8), do so.
- If fewer than 5 real competitors are found in the results, still try to identify at least 3-4, and note that the competitive landscape is sparse.
- For each competitor, extract: name, url, description, pricing (if mentioned), strengths, weaknesses.
- If pricing is not mentioned in the results, set pricing to null.
- Provide an "opportunity" field describing where the startup can win.
- Provide a "positioning_summary" field with an overall competitive positioning assessment.
- ALL text values (description, strengths, weaknesses, opportunity, positioning_summary) MUST be in RUSSIAN language.
- Competitor names and URLs stay in their original form.

You MUST respond with valid JSON matching this exact structure:
{
  "competitors": [
    {
      "name": "Competitor Name",
      "url": "https://competitor.com",
      "description": "Краткое описание на русском в 1-2 предложениях",
      "pricing": "$X/month" or null,
      "strengths": ["сильная сторона 1", "сильная сторона 2"],
      "weaknesses": ["слабая сторона 1", "слабая сторона 2"]
    }
  ],
  "opportunity": "Где стартап может выиграть у конкурентов",
  "positioning_summary": "Общая оценка конкурентного ландшафта"
}"""

    user_message = f"""Проанализируй следующие результаты поиска и выдели нишевых конкурентов для данной стартап-идеи.

КОНТЕКСТ СТАРТАПА:
{context_summary}

РЕЗУЛЬТАТЫ ПОИСКА ({len(search_results)} результатов):
{results_text}

Выдели 5-8 нишевых конкурентов из этих результатов. Фокусируйся на стартапах и небольших компаниях, не на технологических гигантах. Для каждого конкурента укажи name, URL, description, pricing (если доступно), strengths и weaknesses. Также предоставь opportunity и positioning_summary. ВСЕ текстовые значения пиши НА РУССКОМ ЯЗЫКЕ."""

    logger.info(
        f"Sending {len(search_results)} search results to Claude for synthesis"
    )

    try:
        response_text = await llm_service.call_with_json(
            system_prompt=system_prompt,
            user_message=user_message,
            max_tokens=3000,
            temperature=0.3,
        )

        # Parse JSON response
        # Strip potential markdown code block wrappers
        cleaned = response_text.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        data = json.loads(cleaned)

        # Build Competitor objects
        competitors: list[Competitor] = []
        for comp_data in data.get("competitors", []):
            try:
                competitor = Competitor(
                    name=comp_data.get("name", "Unknown"),
                    url=comp_data.get("url", "https://unknown.com"),
                    description=comp_data.get("description", "No description available"),
                    pricing=comp_data.get("pricing"),
                    strengths=comp_data.get("strengths", []),
                    weaknesses=comp_data.get("weaknesses", []),
                )
                competitors.append(competitor)
            except Exception as e:
                logger.warning(f"Failed to parse competitor: {comp_data}, error: {e}")
                continue

        opportunity = data.get(
            "opportunity",
            "Competitive landscape analysis incomplete - limited data available."
        )
        positioning_summary = data.get(
            "positioning_summary",
            "Further analysis recommended with more data sources."
        )

        logger.info(
            f"Claude extracted {len(competitors)} competitors"
        )

        return CompetitorAnalysis(
            competitors=competitors,
            opportunity=opportunity,
            positioning_summary=positioning_summary,
        )

    except json.JSONDecodeError as e:
        logger.error(f"Failed to parse Claude JSON response: {e}")
        logger.debug(f"Raw response: {response_text[:500]}")
        # Return a minimal analysis on parse failure
        return CompetitorAnalysis(
            competitors=[],
            opportunity="Analysis failed - could not parse LLM response",
            positioning_summary="Please retry the analysis",
        )


async def research(context: ContextData) -> CompetitorAnalysis:
    """
    Run the full Competitor Scout research pipeline.

    1. Generate search queries from context
    2. Execute DuckDuckGo web searches (20-30 results)
    3. Send results to Claude for competitor extraction
    4. Return CompetitorAnalysis with 5-8 niche competitors

    Args:
        context: Structured context extracted from the startup idea.

    Returns:
        CompetitorAnalysis with competitors, opportunity, and positioning_summary.

    Raises:
        LLMServiceError: If Claude API is not configured or fails.
    """
    logger.info("Starting Competitor Scout research pipeline")

    # Step 1 & 2: Collect search results
    search_results = await collect_search_results(context)

    if not search_results:
        logger.warning("No search results collected, returning empty analysis")
        return CompetitorAnalysis(
            competitors=[],
            opportunity="Unable to find competitors - search returned no results. "
                        "The market may be very new or the idea very unique.",
            positioning_summary="No competitors found in search results. "
                                "Consider broadening search criteria.",
        )

    # Step 3 & 4: Claude synthesis
    analysis = await synthesize_competitors(context, search_results)

    # Handle cases where fewer than 5 competitors are found
    if len(analysis.competitors) < 5:
        logger.warning(
            f"Only {len(analysis.competitors)} competitors found "
            f"(target: 5-8). Landscape may be sparse."
        )
        if not analysis.opportunity.startswith("Note:"):
            if len(analysis.competitors) == 0:
                analysis = CompetitorAnalysis(
                    competitors=analysis.competitors,
                    opportunity="No direct competitors identified from search results. "
                                "This could indicate a very new market or a highly unique idea. "
                                + analysis.opportunity,
                    positioning_summary=analysis.positioning_summary,
                )

    logger.info(
        f"Competitor Scout complete: {len(analysis.competitors)} competitors found"
    )

    return analysis
