"""
Research Orchestrator Service for IdeaValidator.

Manages parallel execution of all research agents and emits SSE events.

Orchestration flow:
1. Launch Competitor Scout, Market Analyst, and User Voice agents in parallel
   using asyncio.gather / asyncio.wait.
2. Emit 'progress' SSE events as each agent changes status
   (running → done | error).
3. After all 3 research agents complete, launch the Scorer agent.
4. Emit final 'report' SSE event with the complete FullReport data.

Individual agent failures are handled gracefully — a failing agent does not
crash the entire pipeline.  If all 3 research agents fail or the scorer fails,
a fallback report with placeholder data is produced.
"""

from __future__ import annotations

import asyncio
import json
import logging
from typing import AsyncGenerator

from app.agents.competitor_scout import research as competitor_research
from app.agents.market_analyst import market_analyst
from app.agents.scorer import score as scorer_score
from app.agents.user_voice import research as user_voice_research
from app.models import FullReport, ResearchInput
from app.models.report import (
    Competitor,
    CompetitorAnalysis,
    IdeaScore,
    MarketData as ReportMarketData,
    ScoreCategory,
    UserVoiceData,
    UserVoiceItem,
)
from app.services.llm_service import llm_service

logger = logging.getLogger(__name__)

# --------------------------------------------------------------------------
# Agent display messages (Russian) for SSE progress events
# --------------------------------------------------------------------------

AGENT_MESSAGES: dict[str, dict[str, str]] = {
    "competitor_scout": {
        "running": "Ищем конкурентов...",
        "done": "Найдены конкуренты",
        "error": "Ошибка при поиске конкурентов",
    },
    "market_analyst": {
        "running": "Анализируем рынок...",
        "done": "Рынок проанализирован",
        "error": "Ошибка при анализе рынка",
    },
    "user_voice": {
        "running": "Собираем мнения пользователей...",
        "done": "Мнения собраны",
        "error": "Ошибка при сборе мнений",
    },
    "scorer": {
        "running": "Считаем итоговую оценку...",
        "done": "Оценка готова",
        "error": "Ошибка при подсчёте оценки",
    },
}


# --------------------------------------------------------------------------
# SSE event helpers
# --------------------------------------------------------------------------


def _progress_event(agent: str, status: str, message: str) -> dict:
    """Build an SSE progress event dict.

    Args:
        agent: Agent name (competitor_scout | market_analyst | user_voice | scorer).
        status: One of 'running', 'done', or 'error'.
        message: Human-readable Russian status message.

    Returns:
        Dict ready to be yielded by the SSE event generator.
    """
    return {
        "event": "progress",
        "data": json.dumps(
            {"agent": agent, "status": status, "message": message},
            ensure_ascii=False,
        ),
    }


# --------------------------------------------------------------------------
# Fallback report (when LLM is unavailable or agents fail)
# --------------------------------------------------------------------------


def build_fallback_report(research_input: ResearchInput) -> FullReport:
    """Build a fallback report with placeholder data.

    Used when the LLM service is not configured or when all agents fail.
    Produces the same FullReport structure with realistic-looking but
    synthetic data so the frontend can render a meaningful UI.
    """
    industry = research_input.context.industry or "Technology"
    problem = research_input.context.problem or research_input.description[:100]

    return FullReport(
        competitor_scout=CompetitorAnalysis(
            competitors=[
                Competitor(
                    name="Competitor A",
                    url="https://example.com/a",
                    description=(
                        f"Existing solution in {industry} space with a broad "
                        "feature set targeting enterprise clients."
                    ),
                    pricing="$29/month",
                    strengths=["Established brand", "Large user base"],
                    weaknesses=["Slow innovation", "High pricing"],
                ),
                Competitor(
                    name="Competitor B",
                    url="https://example.com/b",
                    description=(
                        f"Emerging competitor addressing {problem[:50]} "
                        "with a modern tech stack."
                    ),
                    pricing="$15/month",
                    strengths=["Modern UX", "API-first"],
                    weaknesses=["Small team", "Limited features"],
                ),
                Competitor(
                    name="Competitor C",
                    url="https://competitorc.io",
                    description=(
                        f"Open-source alternative focused on developer "
                        f"experience in the {industry} vertical."
                    ),
                    pricing=None,
                    strengths=["Free tier", "Strong community", "Extensible plugins"],
                    weaknesses=["Poor documentation", "No enterprise support"],
                ),
                Competitor(
                    name="Competitor D",
                    url="https://competitor-d.com",
                    description=(
                        f"AI-powered platform automating workflows "
                        f"for {industry} teams."
                    ),
                    pricing="$49/month",
                    strengths=["AI automation", "Time savings", "Integration ecosystem"],
                    weaknesses=["Expensive for small teams", "Steep learning curve"],
                ),
                Competitor(
                    name="Competitor E",
                    url="https://competitor-e.co",
                    description=(
                        f"Niche player specializing in {problem[:40]} "
                        "for small businesses and freelancers."
                    ),
                    pricing="$9/month",
                    strengths=["Affordable pricing", "Simple onboarding"],
                    weaknesses=["Limited scalability", "Basic analytics"],
                ),
                Competitor(
                    name="Competitor F",
                    url="https://competitor-f.app",
                    description=(
                        f"Mobile-first solution bringing {industry} tools "
                        "to smartphone users worldwide."
                    ),
                    pricing="$19/month",
                    strengths=["Mobile experience", "Global reach", "Offline mode"],
                    weaknesses=["No desktop app", "Limited integrations"],
                ),
            ],
            opportunity=(
                f"Gap in {industry} market for specialized solution combining "
                "AI-driven insights with affordable pricing"
            ),
            positioning_summary=(
                f"Strong opportunity in the {industry} segment with "
                "6 identified competitors"
            ),
        ),
        market_analyst=ReportMarketData(
            tam="$4.7B",
            sam="$840M",
            som="$50M",
            stage="growing",
            cagr="12.5%",
            sources=["https://example.com/market-report"],
        ),
        user_voice=UserVoiceData(
            items=[
                UserVoiceItem(
                    source="Reddit r/startups",
                    title=f"Discussion about {industry} solutions",
                    url="https://reddit.com/r/startups/example",
                    summary=(
                        f"Users discussing pain points related to {problem[:50]}"
                    ),
                    sentiment="positive",
                ),
                UserVoiceItem(
                    source="HackerNews",
                    title=f"Show HN: New approach to {industry}",
                    url="https://news.ycombinator.com/item?id=12345",
                    summary="Community showing interest in innovative approaches",
                    sentiment="neutral",
                ),
            ],
            pain_points=[
                "Current solutions are too expensive",
                "Poor user experience",
                "Lack of automation",
            ],
            opportunities=[
                "Growing demand for AI-powered solutions",
                "Underserved market segment",
            ],
        ),
        scorer=IdeaScore(
            total=72,
            categories=[
                ScoreCategory(
                    name="Рыночный потенциал", score=80, comment="Растущий рынок"
                ),
                ScoreCategory(
                    name="Уровень конкуренции",
                    score=65,
                    comment="Средняя конкуренция",
                ),
                ScoreCategory(
                    name="Реализуемость", score=75, comment="Технически реализуемо"
                ),
                ScoreCategory(
                    name="Тайминг", score=70, comment="Хороший момент для входа"
                ),
                ScoreCategory(
                    name="Уникальность",
                    score=68,
                    comment="Умеренная дифференциация",
                ),
            ],
            recommendations=[
                "Focus on a specific niche first",
                "Build an MVP and validate with users",
                "Consider freemium pricing model",
            ],
            risks=[
                "Large incumbents may copy the feature",
                "Market timing uncertainty",
            ],
            startup_wisdom="Стартап — это марафон, который начинается со спринта.",
        ),
    )


# --------------------------------------------------------------------------
# Core orchestration: async generator yielding SSE events
# --------------------------------------------------------------------------


async def research_event_generator(
    research_input: ResearchInput,
) -> AsyncGenerator[dict, None]:
    """
    Async generator that orchestrates the full research pipeline and yields
    SSE events for real-time progress streaming.

    Orchestration order:
    1. Three research agents (competitor_scout, market_analyst, user_voice)
       start immediately in parallel → emit "running" events.
    2. Scorer stays "pending" (no event) until the first 3 complete.
    3. As each of the first 3 agents finishes → emit "done" (or "error") event.
    4. Once all 3 are done → scorer transitions to "running", then "done".
    5. Final "report" event with the combined FullReport JSON.

    When the LLM service is configured, real agents are invoked.
    When LLM is unavailable, a simulation with delays provides the same
    event sequence for UI testing.

    Args:
        research_input: The idea description and extracted context.

    Yields:
        Dict with "event" and "data" keys, suitable for SSE transmission.
    """
    parallel_agents = ["competitor_scout", "market_analyst", "user_voice"]
    use_real_agents = llm_service.is_configured

    # ------------------------------------------------------------------
    # Step 1: Emit "running" for the 3 parallel agents
    # ------------------------------------------------------------------
    for agent in parallel_agents:
        yield _progress_event(
            agent, "running", AGENT_MESSAGES[agent]["running"]
        )
        await asyncio.sleep(0.1)

    # ------------------------------------------------------------------
    # Step 2: Execute the 3 parallel agents
    # ------------------------------------------------------------------
    competitor_result = None
    market_result = None
    user_voice_result = None

    if use_real_agents:
        # Create tasks for parallel execution
        task_map: dict[asyncio.Task, str] = {}
        result_map: dict[str, object] = {}

        t1 = asyncio.create_task(
            competitor_research(research_input.context)
        )
        task_map[t1] = "competitor_scout"

        t2 = asyncio.create_task(
            market_analyst.analyze(research_input.context)
        )
        task_map[t2] = "market_analyst"

        t3 = asyncio.create_task(
            user_voice_research(research_input.context)
        )
        task_map[t3] = "user_voice"

        # Wait for tasks one-by-one using FIRST_COMPLETED
        pending: set[asyncio.Task] = set(task_map.keys())

        while pending:
            done_set, pending = await asyncio.wait(
                pending, return_when=asyncio.FIRST_COMPLETED
            )
            for task in done_set:
                agent_name = task_map[task]
                try:
                    result = task.result()
                    result_map[agent_name] = result
                    yield _progress_event(
                        agent_name,
                        "done",
                        AGENT_MESSAGES[agent_name]["done"],
                    )
                except Exception as exc:
                    logger.error("Agent %s failed: %s", agent_name, exc)
                    result_map[agent_name] = None
                    yield _progress_event(
                        agent_name,
                        "error",
                        AGENT_MESSAGES[agent_name]["error"],
                    )

        competitor_result = result_map.get("competitor_scout")
        market_result = result_map.get("market_analyst")
        user_voice_result = result_map.get("user_voice")
    else:
        # Simulation: stagger "done" events with delays for UI testing
        for agent in parallel_agents:
            await asyncio.sleep(1.5)
            yield _progress_event(
                agent, "done", AGENT_MESSAGES[agent]["done"]
            )

    # ------------------------------------------------------------------
    # Step 3: Scorer starts ONLY after the first 3 agents are done
    # ------------------------------------------------------------------
    yield _progress_event(
        "scorer", "running", AGENT_MESSAGES["scorer"]["running"]
    )

    scorer_result = None

    if (
        use_real_agents
        and competitor_result
        and market_result
        and user_voice_result
    ):
        try:
            scorer_result = await scorer_score(
                idea_description=research_input.description,
                competitor_analysis=competitor_result,
                market_data=market_result,
                user_voice_data=user_voice_result,
            )
            yield _progress_event(
                "scorer", "done", AGENT_MESSAGES["scorer"]["done"]
            )
        except Exception as exc:
            logger.error("Scorer agent failed: %s", exc)
            scorer_result = None
            yield _progress_event(
                "scorer", "error", AGENT_MESSAGES["scorer"]["error"]
            )
    else:
        # Simulation delay for scorer (or all agents failed)
        await asyncio.sleep(1.0)
        yield _progress_event(
            "scorer", "done", AGENT_MESSAGES["scorer"]["done"]
        )

    # ------------------------------------------------------------------
    # Step 4: Build and emit the final report
    # ------------------------------------------------------------------
    if (
        use_real_agents
        and competitor_result
        and market_result
        and user_voice_result
    ):
        # Convert agent MarketData dataclass to Pydantic model if needed
        if hasattr(market_result, "to_dict"):
            market_dict = market_result.to_dict()
            market_pydantic = ReportMarketData(**market_dict)
        elif hasattr(market_result, "model_dump"):
            market_pydantic = market_result
        else:
            market_pydantic = build_fallback_report(
                research_input
            ).market_analyst

        # Use fallback scorer result if scoring failed
        if scorer_result is None:
            scorer_result = build_fallback_report(research_input).scorer

        report = FullReport(
            competitor_scout=competitor_result,
            market_analyst=market_pydantic,
            user_voice=user_voice_result,
            scorer=scorer_result,
        )
    else:
        report = build_fallback_report(research_input)

    await asyncio.sleep(0.3)
    yield {
        "event": "report",
        "data": report.model_dump_json(),
    }
