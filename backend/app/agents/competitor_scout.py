"""
Competitor Scout Agent.

Research agent that finds niche competitors for a startup idea.
Phase 1: Search query generation from structured context.
Phase 2: DuckDuckGo search execution and Claude synthesis (future feature).

The agent generates 2-3 English search queries optimized for finding
niche/startup competitors rather than obvious tech giants.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from app.models.idea import ContextData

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

    # Cap at 3 queries maximum
    queries = queries[:3]

    logger.info(
        f"Generated {len(queries)} competitor search queries: {queries}"
    )

    return CompetitorSearchQueries(
        queries=queries,
        context_used=context_used,
    )
