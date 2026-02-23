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
    industry = research_input.context.industry or "Технологии"
    problem = research_input.context.problem or research_input.description[:100]

    return FullReport(
        competitor_scout=CompetitorAnalysis(
            competitors=[
                Competitor(
                    name="Конкурент A",
                    url="https://example.com/a",
                    description=(
                        f"Существующее решение в сфере {industry} с широким "
                        "набором функций для корпоративных клиентов."
                    ),
                    pricing="$29/мес",
                    strengths=["Известный бренд", "Большая база пользователей"],
                    weaknesses=["Медленное развитие", "Высокая цена"],
                ),
                Competitor(
                    name="Конкурент B",
                    url="https://example.com/b",
                    description=(
                        f"Новый конкурент, решающий проблему {problem[:50]} "
                        "с использованием современного стека технологий."
                    ),
                    pricing="$15/мес",
                    strengths=["Современный UX", "API-first подход"],
                    weaknesses=["Маленькая команда", "Ограниченный функционал"],
                ),
                Competitor(
                    name="Конкурент C",
                    url="https://competitorc.io",
                    description=(
                        f"Open-source альтернатива с фокусом на удобство "
                        f"для разработчиков в сегменте {industry}."
                    ),
                    pricing=None,
                    strengths=["Бесплатный тариф", "Активное сообщество", "Расширяемые плагины"],
                    weaknesses=["Слабая документация", "Нет корпоративной поддержки"],
                ),
                Competitor(
                    name="Конкурент D",
                    url="https://competitor-d.com",
                    description=(
                        f"AI-платформа для автоматизации рабочих процессов "
                        f"команд в сфере {industry}."
                    ),
                    pricing="$49/мес",
                    strengths=["AI-автоматизация", "Экономия времени", "Экосистема интеграций"],
                    weaknesses=["Дорого для малого бизнеса", "Сложное обучение"],
                ),
                Competitor(
                    name="Конкурент E",
                    url="https://competitor-e.co",
                    description=(
                        f"Нишевой игрок, специализирующийся на {problem[:40]} "
                        "для малого бизнеса и фрилансеров."
                    ),
                    pricing="$9/мес",
                    strengths=["Доступная цена", "Простой онбординг"],
                    weaknesses=["Ограниченная масштабируемость", "Базовая аналитика"],
                ),
                Competitor(
                    name="Конкурент F",
                    url="https://competitor-f.app",
                    description=(
                        f"Мобильное решение для пользователей {industry} "
                        "по всему миру."
                    ),
                    pricing="$19/мес",
                    strengths=["Мобильный опыт", "Глобальный охват", "Оффлайн-режим"],
                    weaknesses=["Нет десктоп-версии", "Мало интеграций"],
                ),
            ],
            opportunity=(
                f"Незанятая ниша на рынке {industry} для специализированного решения, "
                "сочетающего AI-аналитику с доступной ценой"
            ),
            positioning_summary=(
                f"Сильная возможность в сегменте {industry} — "
                "выявлено 6 конкурентов"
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
                    title=f"Обсуждение решений в сфере {industry}",
                    url="https://reddit.com/r/startups/example",
                    summary=(
                        f"Пользователи обсуждают проблемы, связанные с {problem[:50]}"
                    ),
                    sentiment="positive",
                ),
                UserVoiceItem(
                    source="HackerNews",
                    title=f"Show HN: Новый подход к {industry}",
                    url="https://news.ycombinator.com/item?id=12345",
                    summary="Сообщество проявляет интерес к инновационным подходам",
                    sentiment="neutral",
                ),
            ],
            pain_points=[
                "Существующие решения слишком дорогие",
                "Плохой пользовательский опыт",
                "Отсутствие автоматизации",
            ],
            opportunities=[
                "Растущий спрос на AI-решения",
                "Недообслуженный сегмент рынка",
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
                "Сфокусируйтесь на конкретной нише",
                "Создайте MVP и протестируйте с пользователями",
                "Рассмотрите freemium-модель ценообразования",
            ],
            risks=[
                "Крупные игроки могут скопировать функционал",
                "Неопределённость с таймингом выхода на рынок",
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
        # Simulation: stagger "done" events with brief delays for UI feedback
        for agent in parallel_agents:
            await asyncio.sleep(0.8)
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
        await asyncio.sleep(0.5)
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

    yield {
        "event": "report",
        "data": report.model_dump_json(),
    }
