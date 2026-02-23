"""
Pydantic models for the research report data structures.

Defines models for each research agent's output:
  - CompetitorAnalysis (Competitor Scout agent)
  - MarketData (Market Analyst agent)
  - UserVoiceData (User Voice agent)
  - IdeaScore (Scorer agent)
  - FullReport (combined report from all agents)

These models are used for API response serialization/validation
in the SSE research pipeline and the final report endpoint.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Competitor Scout Models
# ---------------------------------------------------------------------------


class Competitor(BaseModel):
    """A single competitor discovered by the Competitor Scout agent."""

    name: str = Field(
        ...,
        description="Competitor company or product name",
    )
    url: str = Field(
        ...,
        description="URL to the competitor's website (https://...)",
    )
    description: str = Field(
        ...,
        description="Brief description of the competitor (1-2 sentences)",
    )
    pricing: str | None = Field(
        default=None,
        description="Pricing information (e.g., 'от $450/мес') or null if unknown",
    )
    strengths: list[str] = Field(
        default_factory=list,
        description="List of competitor strengths",
    )
    weaknesses: list[str] = Field(
        default_factory=list,
        description="List of competitor weaknesses",
    )


class CompetitorAnalysis(BaseModel):
    """Result from the Competitor Scout research agent.

    Contains a list of 5-8 niche competitors with analysis,
    plus an overall opportunity assessment and positioning summary.
    """

    competitors: list[Competitor] = Field(
        default_factory=list,
        description="List of discovered competitors (5-8 items)",
    )
    opportunity: str = Field(
        ...,
        description="Where the startup idea can win against existing competitors",
    )
    positioning_summary: str = Field(
        ...,
        description="Overall competitive positioning summary",
    )


# ---------------------------------------------------------------------------
# Market Analyst Models
# ---------------------------------------------------------------------------


class MarketData(BaseModel):
    """Market data from the Market Analyst research agent.

    Contains TAM/SAM/SOM estimates, market stage, CAGR,
    and sources used for the analysis.
    """

    tam: str = Field(
        ...,
        description="Total Addressable Market size (e.g., '$4.7B')",
    )
    sam: str = Field(
        ...,
        description="Serviceable Addressable Market size (e.g., '$840M')",
    )
    som: str = Field(
        ...,
        description="Serviceable Obtainable Market size (e.g., '$50M')",
    )
    stage: Literal["growing", "emerging", "mature"] = Field(
        ...,
        description="Current market stage",
    )
    cagr: str = Field(
        ...,
        description="Compound Annual Growth Rate (e.g., '12.5%')",
    )
    sources: list[str] = Field(
        default_factory=list,
        description="Source URLs used for market data (up to 5)",
    )


# ---------------------------------------------------------------------------
# User Voice Models
# ---------------------------------------------------------------------------


class UserVoiceItem(BaseModel):
    """A single discussion item from Reddit or HackerNews."""

    source: str = Field(
        ...,
        description="Discussion source (e.g., 'Reddit r/startups', 'HackerNews')",
    )
    title: str = Field(
        ...,
        description="Discussion title",
    )
    url: str = Field(
        ...,
        description="URL to the discussion",
    )
    summary: str = Field(
        ...,
        description="Brief summary of the discussion content",
    )
    sentiment: Literal["positive", "negative", "neutral"] = Field(
        ...,
        description="Overall sentiment of the discussion",
    )


class UserVoiceData(BaseModel):
    """Result from the User Voice research agent.

    Contains relevant discussion items from Reddit and HackerNews,
    plus synthesized pain points and opportunities.
    """

    items: list[UserVoiceItem] = Field(
        default_factory=list,
        description="List of relevant discussion items from Reddit/HN",
    )
    pain_points: list[str] = Field(
        default_factory=list,
        description="Synthesized pain points (3-5 items)",
    )
    opportunities: list[str] = Field(
        default_factory=list,
        description="Synthesized opportunities (2-3 items)",
    )


# ---------------------------------------------------------------------------
# Scorer Models
# ---------------------------------------------------------------------------


class ScoreCategory(BaseModel):
    """A single scoring subcategory with a 0-100 score and comment."""

    name: str = Field(
        ...,
        description="Category name (e.g., 'Рыночный потенциал', 'Уровень конкуренции')",
    )
    score: int = Field(
        ...,
        ge=0,
        le=100,
        description="Score from 0 to 100",
    )
    comment: str = Field(
        ...,
        description="Brief comment explaining the score",
    )


class IdeaScore(BaseModel):
    """Final scoring and recommendations from the Scorer agent.

    Combines all research data into a total score (0-100),
    category breakdowns, actionable recommendations, identified risks,
    and a witty startup wisdom joke in Russian.
    """

    total: int = Field(
        ...,
        ge=0,
        le=100,
        description="Overall idea score from 0 to 100",
    )
    categories: list[ScoreCategory] = Field(
        default_factory=list,
        description="Score breakdown by category (5 categories)",
    )
    recommendations: list[str] = Field(
        default_factory=list,
        description="Actionable recommendations (exactly 3)",
    )
    risks: list[str] = Field(
        default_factory=list,
        description="Identified risks (2-3 items)",
    )
    startup_wisdom: str = Field(
        ...,
        description="Witty Russian joke/metaphor based on the analysis results",
    )


# ---------------------------------------------------------------------------
# Full Report Model
# ---------------------------------------------------------------------------


class FullReport(BaseModel):
    """The complete research report combining all agent results.

    This is the final output of the research pipeline, sent as the
    'report' SSE event once all 4 agents have completed.
    """

    competitor_scout: CompetitorAnalysis = Field(
        ...,
        description="Competitor analysis results",
    )
    market_analyst: MarketData = Field(
        ...,
        description="Market analysis results",
    )
    user_voice: UserVoiceData = Field(
        ...,
        description="User voice research results",
    )
    scorer: IdeaScore = Field(
        ...,
        description="Scoring and recommendations",
    )
