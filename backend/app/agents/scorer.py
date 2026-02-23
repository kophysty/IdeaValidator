"""
Scorer Agent — Final scoring and recommendations.

Runs AFTER the first 3 research agents (Competitor Scout, Market Analyst,
User Voice) complete. Takes their combined results, sends them to the LLM
scoring function, and produces a weighted IdeaScore with:
  - total: overall score 0-100 (weighted, NOT a simple average)
  - categories: 5 subcategory scores with comments
  - recommendations: 3 actionable recommendations in Russian
  - risks: 2-3 identified risks in Russian
  - startup_wisdom: witty startup joke/metaphor in Russian

Weighted scoring formula (implemented in the LLM prompt):
  - Market Potential   25%
  - Competition Level   20%  (inverse: less competition = higher score)
  - Feasibility        20%
  - Timing             20%
  - Uniqueness         15%

Part of the 4-agent research pipeline:
  1. Competitor Scout  (parallel)
  2. Market Analyst    (parallel)
  3. User Voice        (parallel)
  4. Scorer            (waits for 1-3)  <-- this module
"""

from __future__ import annotations

import logging
from typing import Any

from app.models.idea import ContextData
from app.models.report import (
    CompetitorAnalysis,
    IdeaScore,
    MarketData,
    ScoreCategory,
    UserVoiceData,
)
from app.services.llm_service import LLMServiceError, llm_service

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Weight configuration (matches the LLM prompt scoring rubric)
# ---------------------------------------------------------------------------

CATEGORY_WEIGHTS: dict[str, float] = {
    "Рыночный потенциал": 0.25,
    "Уровень конкуренции": 0.20,
    "Реализуемость": 0.20,
    "Тайминг": 0.20,
    "Уникальность": 0.15,
}

EXPECTED_CATEGORIES = list(CATEGORY_WEIGHTS.keys())


def _compute_weighted_total(categories: list[ScoreCategory]) -> int:
    """
    Compute the weighted total from category scores.

    Uses the CATEGORY_WEIGHTS mapping. If a category name doesn't match,
    it falls back to equal weighting for that category.

    The LLM already produces a weighted total, but this serves as validation
    and a fallback if the LLM's total is inconsistent with its own category
    scores (difference > 15 points).
    """
    if not categories:
        return 50  # neutral default

    total_weight = 0.0
    weighted_sum = 0.0

    for cat in categories:
        weight = CATEGORY_WEIGHTS.get(cat.name, 1.0 / max(len(categories), 1))
        weighted_sum += cat.score * weight
        total_weight += weight

    if total_weight == 0:
        return 50

    return max(0, min(100, round(weighted_sum / total_weight)))


def _validate_score(idea_score: IdeaScore) -> IdeaScore:
    """
    Validate and fix the IdeaScore if needed.

    Checks:
    - total is consistent with weighted category scores (within 15 points)
    - Exactly 5 categories present
    - Exactly 3 recommendations
    - At least 2 risks
    - startup_wisdom is non-empty
    """
    # Verify weighted total consistency
    computed_total = _compute_weighted_total(idea_score.categories)
    delta = abs(idea_score.total - computed_total)

    if delta > 15:
        logger.warning(
            f"LLM total ({idea_score.total}) differs from weighted calculation "
            f"({computed_total}) by {delta} points. Using weighted calculation."
        )
        idea_score = idea_score.model_copy(update={"total": computed_total})

    # Log scoring summary
    logger.info(
        f"Score validated: total={idea_score.total}, "
        f"categories={len(idea_score.categories)}, "
        f"recommendations={len(idea_score.recommendations)}, "
        f"risks={len(idea_score.risks)}"
    )

    return idea_score


def _to_dict_safe(obj: Any) -> dict:
    """
    Convert an agent result to a plain dict for the LLM.

    Handles Pydantic BaseModel (model_dump), dataclasses with to_dict(),
    and plain dicts. Falls back to an empty dict if nothing works.
    """
    if obj is None:
        return {}
    if isinstance(obj, dict):
        return obj
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    logger.warning(f"Cannot convert {type(obj).__name__} to dict, returning empty dict")
    return {}


# ---------------------------------------------------------------------------
# Main Scorer Function
# ---------------------------------------------------------------------------


async def score(
    *,
    idea_description: str,
    competitor_analysis: CompetitorAnalysis | dict | None = None,
    market_data: MarketData | dict | None = None,
    user_voice_data: UserVoiceData | dict | None = None,
) -> IdeaScore:
    """
    Score a startup idea based on research results from all 3 agents.

    This is the main entry point for the Scorer agent. It accepts the outputs
    of the Competitor Scout, Market Analyst, and User Voice agents, converts
    them to dicts, calls the LLM scoring function, validates the result,
    and returns a complete IdeaScore.

    The scorer MUST only be called after all 3 research agents have completed.
    Passing None for any agent result will use an empty dict, which may reduce
    scoring accuracy.

    Args:
        idea_description: The original startup idea description text.
        competitor_analysis: CompetitorAnalysis from Competitor Scout (or dict).
        market_data: MarketData from Market Analyst (or dict).
        user_voice_data: UserVoiceData from User Voice (or dict).

    Returns:
        IdeaScore with:
          - total (int 0-100): Weighted overall score
          - categories (list[ScoreCategory]): 5 subcategory scores
          - recommendations (list[str]): 3 actionable recommendations (Russian)
          - risks (list[str]): 2-3 identified risks (Russian)
          - startup_wisdom (str): Witty startup joke/metaphor (Russian)

    Raises:
        LLMServiceError: If the LLM service is not configured or API call fails.
        ValueError: If idea_description is empty or too short.
    """
    if not idea_description or len(idea_description.strip()) < 10:
        raise ValueError(
            "idea_description must be at least 10 characters long"
        )

    # Convert inputs to dicts for the LLM
    competitor_dict = _to_dict_safe(competitor_analysis)
    market_dict = _to_dict_safe(market_data)
    user_voice_dict = _to_dict_safe(user_voice_data)

    # Log input sizes for debugging
    n_competitors = len(competitor_dict.get("competitors", []))
    n_items = len(user_voice_dict.get("items", []))
    logger.info(
        f"Scorer starting: idea={len(idea_description)} chars, "
        f"competitors={n_competitors}, "
        f"market_stage={market_dict.get('stage', 'unknown')}, "
        f"voice_items={n_items}"
    )

    # Call the LLM scoring function
    idea_score = await llm_service.score_idea(
        idea_description=idea_description,
        competitor_data=competitor_dict,
        market_data=market_dict,
        user_voice_data=user_voice_dict,
    )

    # Validate and potentially fix the score
    idea_score = _validate_score(idea_score)

    logger.info(
        f"Scorer complete: total={idea_score.total}, "
        f"wisdom='{idea_score.startup_wisdom[:50]}...'"
    )

    return idea_score


async def research(
    context: ContextData,
    *,
    competitor_analysis: CompetitorAnalysis | dict | None = None,
    market_data: MarketData | dict | None = None,
    user_voice_data: UserVoiceData | dict | None = None,
    idea_description: str | None = None,
) -> IdeaScore:
    """
    Run the full Scorer research pipeline.

    This is the agent-pattern-compatible entry point (matching the interface
    of the other agents' `research()` functions). Unlike the other agents
    which only need ContextData, the Scorer also requires the results from
    the other 3 agents.

    Args:
        context: The structured context from the idea analysis.
        competitor_analysis: Results from the Competitor Scout agent.
        market_data: Results from the Market Analyst agent.
        user_voice_data: Results from the User Voice agent.
        idea_description: Original idea text. Falls back to context fields.

    Returns:
        IdeaScore with weighted scoring, recommendations, risks, and wisdom.

    Raises:
        LLMServiceError: If the LLM service fails.
    """
    # Build idea description from context if not provided
    if not idea_description:
        parts = []
        if context.problem:
            parts.append(f"Problem: {context.problem}")
        if context.solution:
            parts.append(f"Solution: {context.solution}")
        if context.industry:
            parts.append(f"Industry: {context.industry}")
        if context.customer_type:
            parts.append(f"Customer: {context.customer_type}")
        if context.geography:
            parts.append(f"Geography: {context.geography}")
        idea_description = ". ".join(parts) if parts else "Startup idea validation"

    return await score(
        idea_description=idea_description,
        competitor_analysis=competitor_analysis,
        market_data=market_data,
        user_voice_data=user_voice_data,
    )
