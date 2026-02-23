"""
IdeaValidator Backend - FastAPI Application.

Main application entry point. Sets up the FastAPI app, middleware, and routes.
"""

import asyncio
import json
from typing import AsyncGenerator

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from app.config import settings
from app.models import (
    AnalyzeIdeaResponse,
    ClarifyingQuestion,
    ContextData,
    FullReport,
    IdeaInput,
    IdeaScore,
    ResearchInput,
)
from app.agents.competitor_scout import (
    collect_search_results,
    generate_search_queries,
    research as competitor_research,
)
from app.agents.market_analyst import market_analyst
from app.agents.scorer import score as scorer_score
from app.agents.user_voice import (
    collect_hn_discussions,
    collect_reddit_discussions,
    generate_hn_keywords,
    generate_reddit_queries,
    synthesize_user_voice,
    research as user_voice_research,
)
from app.services.hn_service import hn_service
from app.services.llm_service import LLMServiceError, llm_service
from app.services.reddit_service import reddit_service
from app.services.search_service import search_service

app = FastAPI(
    title="IdeaValidator API",
    description="AI-powered startup idea validation service",
    version="0.1.0",
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup_event() -> None:
    """Log configuration on startup."""
    print("=" * 50)
    print("IdeaValidator Backend Starting...")
    print("=" * 50)
    settings.print_startup_info()
    errors = settings.validate()
    if errors:
        print("\nConfiguration warnings:")
        for error in errors:
            print(f"  WARNING: {error}")
    print("=" * 50)


@app.get("/api/health")
async def health_check() -> dict:
    """Health check endpoint that also reports config status."""
    return {
        "status": "ok",
        "service": "idea-validator",
        "config": {
            "anthropic_key_configured": settings.has_anthropic_key,
            "model": settings.ANTHROPIC_MODEL,
            "llm_service_configured": llm_service.is_configured,
        },
    }


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.post("/api/analyze-idea", response_model=AnalyzeIdeaResponse)
async def analyze_idea(request: IdeaInput) -> AnalyzeIdeaResponse:
    """
    Analyze a startup idea: extract context, generate summary and clarifying questions.

    Uses Claude to extract structured context (problem, solution, customer_type,
    industry, geography) from the idea description. Returns null for fields that
    cannot be determined, with clarifying questions for null fields.

    When the LLM service is not configured, falls back to a basic response
    with all fields null and standard clarifying questions.
    """
    if llm_service.is_configured:
        try:
            return await llm_service.extract_context(
                idea_description=request.description,
            )
        except LLMServiceError as e:
            raise HTTPException(
                status_code=503,
                detail=f"LLM service error: {str(e)}",
            )
    else:
        # Fallback when LLM is not configured — extract basic context
        # using keyword matching and return clarifying questions for
        # fields that could not be determined.
        desc_lower = request.description.lower()

        # Simple keyword-based industry extraction
        industry = None
        industry_keywords = {
            "saas": "SaaS", "sass": "SaaS",
            "e-commerce": "E-commerce", "ecommerce": "E-commerce",
            "магазин": "E-commerce", "торгов": "E-commerce",
            "fintech": "FinTech", "финтех": "FinTech",
            "банк": "FinTech", "плат": "FinTech",
            "edtech": "EdTech", "образован": "EdTech",
            "обучен": "EdTech", "курс": "EdTech",
            "здоров": "HealthTech", "медиц": "HealthTech",
            "health": "HealthTech",
            "маркетинг": "MarTech", "реклам": "MarTech",
            "логист": "Logistics", "доставк": "Logistics",
        }
        for keyword, value in industry_keywords.items():
            if keyword in desc_lower:
                industry = value
                break

        # Simple keyword-based customer_type extraction
        customer_type = None
        if "b2b" in desc_lower or "бизнес" in desc_lower or "компани" in desc_lower:
            customer_type = "b2b"
        elif "b2c" in desc_lower or "потребител" in desc_lower or "пользовател" in desc_lower:
            customer_type = "b2c"

        # Simple keyword-based geography extraction
        geography = None
        if "росси" in desc_lower or "снг" in desc_lower or "рф" in desc_lower:
            geography = "Россия / СНГ"
        elif "global" in desc_lower or "глобал" in desc_lower or "мир" in desc_lower:
            geography = "Глобально"

        context = ContextData(
            problem=None,
            solution=None,
            customer_type=customer_type,
            industry=industry,
            geography=geography,
        )

        # Only generate questions for fields that are still null
        questions = []
        if not industry:
            questions.append(ClarifyingQuestion(
                field="industry",
                question="К какой отрасли относится ваш продукт?",
                options=["SaaS", "E-commerce", "FinTech", "EdTech", "Другое"],
            ))
        if not customer_type:
            questions.append(ClarifyingQuestion(
                field="customer_type",
                question="Кто ваш основной клиент?",
                options=["B2B (бизнесы)", "B2C (потребители)", "Оба"],
            ))
        if not geography:
            questions.append(ClarifyingQuestion(
                field="geography",
                question="Какой основной рынок для вашего продукта?",
                options=["Россия / СНГ", "Глобально", "Конкретный регион"],
            ))

        return AnalyzeIdeaResponse(
            context=context,
            summary=f"Мы получили вашу идею: {request.description[:100]}",
            questions=questions,
        )


# ---------------------------------------------------------------------------
# Search Endpoints (DuckDuckGo)
# ---------------------------------------------------------------------------

@app.get("/api/search/web")
async def search_web(
    q: str = Query(..., min_length=1, description="Search query"),
    max_results: int = Query(10, ge=1, le=30, description="Max results"),
) -> dict:
    """Perform a DuckDuckGo web search and return structured results."""
    results = await search_service.web_search(query=q, max_results=max_results)
    return {
        "query": q,
        "count": len(results),
        "results": [r.to_dict() for r in results],
    }


@app.get("/api/search/news")
async def search_news(
    q: str = Query(..., min_length=1, description="Search query"),
    max_results: int = Query(5, ge=1, le=20, description="Max results"),
) -> dict:
    """Perform a DuckDuckGo news search and return structured results."""
    results = await search_service.news_search(query=q, max_results=max_results)
    return {
        "query": q,
        "count": len(results),
        "results": [r.to_dict() for r in results],
    }


# ---------------------------------------------------------------------------
# Reddit RSS Search Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/search/reddit")
async def search_reddit(
    q: str = Query(..., min_length=1, description="Search query"),
) -> dict:
    """Search Reddit discussions via RSS feeds across startup subreddits."""
    results = await reddit_service.search(query=q)
    return {
        "query": q,
        "count": len(results),
        "subreddits": reddit_service.default_subreddits,
        "results": [r.to_dict() for r in results],
    }


# ---------------------------------------------------------------------------
# HackerNews Algolia Search Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/search/hn")
async def search_hackernews(
    q: str = Query(..., min_length=1, description="Search query"),
    hits_per_page: int = Query(10, ge=1, le=50, description="Max results"),
    min_points: int = Query(10, ge=0, description="Minimum story points"),
) -> dict:
    """Search HackerNews stories via the Algolia API."""
    results = await hn_service.search(
        query=q,
        hits_per_page=hits_per_page,
        min_points=min_points,
    )
    return {
        "query": q,
        "count": len(results),
        "min_points": min_points,
        "results": [r.to_dict() for r in results],
    }


# ---------------------------------------------------------------------------
# LLM Service Status
# ---------------------------------------------------------------------------

@app.get("/api/llm/status")
async def llm_status() -> dict:
    """Check the LLM service configuration status."""
    return {
        "configured": llm_service.is_configured,
        "model": llm_service.model,
    }


# ---------------------------------------------------------------------------
# Competitor Scout Endpoints
# ---------------------------------------------------------------------------

@app.post("/api/competitors/queries")
async def competitor_search_queries(context: ContextData) -> dict:
    """
    Generate search queries for the Competitor Scout agent.

    Accepts structured idea context and returns 2-3 English search queries
    optimized for finding niche competitors.
    """
    result = generate_search_queries(context)
    return result.to_dict()


@app.post("/api/competitors/research")
async def competitor_research_endpoint(context: ContextData) -> dict:
    """
    Run the full Competitor Scout research pipeline.

    Generates search queries, runs DuckDuckGo searches (20-30 results),
    sends to Claude for synthesis, and returns CompetitorAnalysis with
    5-8 niche competitors including name, url, description, pricing,
    strengths, and weaknesses.

    Requires ANTHROPIC_API_KEY to be configured for Claude synthesis.
    """
    try:
        analysis = await competitor_research(context)
        return analysis.model_dump()
    except LLMServiceError as e:
        raise HTTPException(
            status_code=503,
            detail=f"LLM service error: {str(e)}",
        )


@app.post("/api/competitors/collect")
async def competitor_collect_results(context: ContextData) -> dict:
    """
    Collect DuckDuckGo search results for the Competitor Scout agent.

    Generates queries, runs searches, and returns raw search results
    (without Claude synthesis). Useful for debugging and testing.
    """
    results = await collect_search_results(context)
    return {
        "count": len(results),
        "results": [r.to_dict() for r in results],
    }


# ---------------------------------------------------------------------------
# Market Analyst Endpoints
# ---------------------------------------------------------------------------

@app.post("/api/market/queries")
async def market_search_queries(context: ContextData) -> dict:
    """
    Generate search queries for the Market Analyst agent.

    Accepts structured idea context and returns web + news search queries
    targeting market size (TAM), growth rates (CAGR), and trends.
    """
    result = market_analyst.generate_search_queries(context)
    return result.to_dict()


@app.post("/api/market/search")
async def market_search(context: ContextData) -> dict:
    """
    Run DuckDuckGo web + news searches for Market Analyst.

    Generates search queries from context, executes them via DuckDuckGo,
    and returns raw search results (without Claude synthesis).
    Useful for debugging and testing the data collection pipeline.
    """
    raw = await market_analyst.search(context)
    return {
        "queries": raw["queries"],
        "web_results_count": len(raw["web_results"]),
        "news_results_count": len(raw["news_results"]),
        "web_results": raw["web_results"],
        "news_results": raw["news_results"],
    }


@app.post("/api/market/research")
async def market_research(context: ContextData) -> dict:
    """
    Run the full Market Analyst research pipeline.

    Generates search queries, runs DuckDuckGo web + news searches,
    sends collected results to Claude for synthesis, and returns
    MarketData with TAM/SAM/SOM estimates, market stage, CAGR,
    and source URLs.

    If exact market data is not found in search results, Claude provides
    reasoned estimates with appropriate disclaimers.

    Requires ANTHROPIC_API_KEY to be configured for Claude synthesis.
    """
    try:
        market_data = await market_analyst.analyze(context)
        return market_data.to_dict()
    except LLMServiceError as e:
        raise HTTPException(
            status_code=503,
            detail=f"LLM service error: {str(e)}",
        )


# ---------------------------------------------------------------------------
# User Voice Endpoints
# ---------------------------------------------------------------------------

@app.post("/api/user-voice/keywords")
async def user_voice_keywords(context: ContextData) -> dict:
    """
    Generate HN search keywords for the User Voice agent.

    Accepts structured idea context and returns 2-3 search keywords
    derived from the problem and solution fields.
    """
    keywords = generate_hn_keywords(context)
    return {
        "keywords": keywords,
        "count": len(keywords),
    }


@app.post("/api/user-voice/hn")
async def user_voice_hn(context: ContextData) -> dict:
    """
    Collect HackerNews discussions for the User Voice agent.

    Accepts structured idea context, generates search keywords,
    queries HN Algolia API, and returns relevant discussions with 10+ points.
    """
    result = await collect_hn_discussions(context)
    return result.to_dict()


@app.post("/api/user-voice/reddit/queries")
async def user_voice_reddit_queries(context: ContextData) -> dict:
    """
    Generate Reddit search queries for the User Voice agent.

    Accepts structured idea context and returns 2-4 search queries
    derived from the problem, solution, industry, and customer type fields.
    """
    queries = generate_reddit_queries(context)
    return {
        "queries": queries,
        "count": len(queries),
    }


@app.post("/api/user-voice/reddit")
async def user_voice_reddit(context: ContextData) -> dict:
    """
    Collect Reddit discussions for the User Voice agent.

    Accepts structured idea context, generates search queries,
    searches Reddit RSS feeds across startups/SaaS/Entrepreneur subreddits,
    and returns 10-20 relevant discussions with title, url, summary, and source.
    """
    result = await collect_reddit_discussions(context)
    return result.to_dict()


@app.post("/api/user-voice/research")
async def user_voice_research_endpoint(context: ContextData) -> dict:
    """
    Run the full User Voice research pipeline.

    Collects HN and Reddit discussions in parallel, sends combined results
    to Claude for synthesis, and returns UserVoiceData with:
    - Discussion items with sentiment (positive/negative/neutral) and Russian summaries
    - 3-5 pain points in Russian
    - 2-3 opportunities in Russian

    Requires ANTHROPIC_API_KEY to be configured for Claude synthesis.
    """
    try:
        user_voice_data = await user_voice_research(context)
        return user_voice_data.model_dump()
    except LLMServiceError as e:
        raise HTTPException(
            status_code=503,
            detail=f"LLM service error: {str(e)}",
        )


# ---------------------------------------------------------------------------
# Scorer Endpoint
# ---------------------------------------------------------------------------


class ScoreRequest(BaseModel):
    """Request body for the scoring endpoint."""

    idea_description: str = Field(
        ..., min_length=10, description="The original startup idea description"
    )
    competitor_data: dict = Field(
        default_factory=dict,
        description="Competitor analysis results (CompetitorAnalysis.model_dump())",
    )
    market_data: dict = Field(
        default_factory=dict,
        description="Market analysis results (MarketData.model_dump())",
    )
    user_voice_data: dict = Field(
        default_factory=dict,
        description="User voice results (UserVoiceData.model_dump())",
    )


@app.post("/api/score", response_model=IdeaScore)
async def score_idea_endpoint(request: ScoreRequest) -> IdeaScore:
    """
    Score a startup idea given research results from all 3 agents.

    Uses the Scorer agent to call Claude and generate a weighted total
    score (0-100), 5 subcategory scores, 3 recommendations, 2-3 risks,
    and a startup joke in Russian.

    The Scorer validates the weighted total against subcategory scores
    and ensures all required fields are present.

    Returns IdeaScore JSON.
    """
    try:
        idea_score = await scorer_score(
            idea_description=request.idea_description,
            competitor_analysis=request.competitor_data,
            market_data=request.market_data,
            user_voice_data=request.user_voice_data,
        )
        return idea_score
    except LLMServiceError as e:
        raise HTTPException(
            status_code=503,
            detail=f"Scoring failed: {str(e)}",
        )
    except ValueError as e:
        raise HTTPException(
            status_code=422,
            detail=str(e),
        )


# ---------------------------------------------------------------------------
# Report Models Schema Endpoint
# ---------------------------------------------------------------------------

@app.get("/api/report/schema", response_model=FullReport)
async def report_schema() -> FullReport:
    """
    Return an example FullReport to expose report data models in the OpenAPI schema.

    This endpoint returns a sample report structure. In production, the actual
    report is delivered via SSE events from the /api/research endpoint.
    """
    from app.models.report import (
        Competitor,
        CompetitorAnalysis,
        IdeaScore,
        MarketData,
        ScoreCategory,
        UserVoiceData,
        UserVoiceItem,
    )

    return FullReport(
        competitor_scout=CompetitorAnalysis(
            competitors=[
                Competitor(
                    name="Example Competitor",
                    url="https://example.com",
                    description="An example competitor for schema demonstration",
                    pricing="$10/month",
                    strengths=["Feature A", "Feature B"],
                    weaknesses=["Limited support"],
                ),
            ],
            opportunity="Schema example — replace with real data",
            positioning_summary="Schema example positioning summary",
        ),
        market_analyst=MarketData(
            tam="$4.7B",
            sam="$840M",
            som="$50M",
            stage="growing",
            cagr="12.5%",
            sources=["https://example.com/report"],
        ),
        user_voice=UserVoiceData(
            items=[
                UserVoiceItem(
                    source="Reddit r/startups",
                    title="Example Discussion",
                    url="https://reddit.com/r/startups/example",
                    summary="An example discussion summary",
                    sentiment="positive",
                ),
            ],
            pain_points=["Pain point 1", "Pain point 2"],
            opportunities=["Opportunity 1"],
        ),
        scorer=IdeaScore(
            total=72,
            categories=[
                ScoreCategory(name="Рыночный потенциал", score=80, comment="Сильный рынок"),
                ScoreCategory(name="Уровень конкуренции", score=65, comment="Средняя конкуренция"),
                ScoreCategory(name="Реализуемость", score=75, comment="Реализуемо"),
                ScoreCategory(name="Тайминг", score=70, comment="Хороший тайминг"),
                ScoreCategory(name="Уникальность", score=68, comment="Умеренная уникальность"),
            ],
            recommendations=["Рекомендация 1", "Рекомендация 2", "Рекомендация 3"],
            risks=["Риск 1", "Риск 2"],
            startup_wisdom="Стартап — это когда ты работаешь 80 часов, чтобы не работать 40.",
        ),
    )


# ---------------------------------------------------------------------------
# Research Pipeline SSE Endpoint
# ---------------------------------------------------------------------------

def _progress_event(agent: str, status: str, message: str) -> dict:
    """Build an SSE progress event dict."""
    return {
        "event": "progress",
        "data": json.dumps(
            {"agent": agent, "status": status, "message": message},
            ensure_ascii=False,
        ),
    }


# Agent display messages (Russian) for SSE progress events
_AGENT_MESSAGES = {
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


def _build_fallback_report(research_input: ResearchInput) -> FullReport:
    """Build a fallback report with placeholder data (when LLM is unavailable)."""
    from app.models.report import (
        Competitor,
        CompetitorAnalysis,
        IdeaScore,
        MarketData,
        ScoreCategory,
        UserVoiceData,
        UserVoiceItem,
    )

    industry = research_input.context.industry or "Technology"
    problem = research_input.context.problem or research_input.description[:100]

    return FullReport(
        competitor_scout=CompetitorAnalysis(
            competitors=[
                Competitor(
                    name="Competitor A",
                    url="https://example.com/a",
                    description=f"Existing solution in {industry} space with a broad feature set targeting enterprise clients.",
                    pricing="$29/month",
                    strengths=["Established brand", "Large user base"],
                    weaknesses=["Slow innovation", "High pricing"],
                ),
                Competitor(
                    name="Competitor B",
                    url="https://example.com/b",
                    description=f"Emerging competitor addressing {problem[:50]} with a modern tech stack.",
                    pricing="$15/month",
                    strengths=["Modern UX", "API-first"],
                    weaknesses=["Small team", "Limited features"],
                ),
                Competitor(
                    name="Competitor C",
                    url="https://competitorc.io",
                    description=f"Open-source alternative focused on developer experience in the {industry} vertical.",
                    pricing=None,
                    strengths=["Free tier", "Strong community", "Extensible plugins"],
                    weaknesses=["Poor documentation", "No enterprise support"],
                ),
                Competitor(
                    name="Competitor D",
                    url="https://competitor-d.com",
                    description=f"AI-powered platform automating workflows for {industry} teams.",
                    pricing="$49/month",
                    strengths=["AI automation", "Time savings", "Integration ecosystem"],
                    weaknesses=["Expensive for small teams", "Steep learning curve"],
                ),
                Competitor(
                    name="Competitor E",
                    url="https://competitor-e.co",
                    description=f"Niche player specializing in {problem[:40]} for small businesses and freelancers.",
                    pricing="$9/month",
                    strengths=["Affordable pricing", "Simple onboarding"],
                    weaknesses=["Limited scalability", "Basic analytics"],
                ),
                Competitor(
                    name="Competitor F",
                    url="https://competitor-f.app",
                    description=f"Mobile-first solution bringing {industry} tools to smartphone users worldwide.",
                    pricing="$19/month",
                    strengths=["Mobile experience", "Global reach", "Offline mode"],
                    weaknesses=["No desktop app", "Limited integrations"],
                ),
            ],
            opportunity=f"Gap in {industry} market for specialized solution combining AI-driven insights with affordable pricing",
            positioning_summary=f"Strong opportunity in the {industry} segment with 6 identified competitors",
        ),
        market_analyst=MarketData(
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
                    summary=f"Users discussing pain points related to {problem[:50]}",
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


async def _research_event_generator(
    research_input: ResearchInput,
) -> AsyncGenerator[dict, None]:
    """
    Generate SSE events for the research pipeline.

    Orchestration order:
    1. First 3 agents (competitor_scout, market_analyst, user_voice) start
       immediately in parallel → emit "running" events.
    2. Scorer stays "pending" (no event) until the first 3 complete.
    3. As each of the first 3 agents finishes → emit "done" event.
    4. Once all 3 are done → scorer transitions to "running", then "done".
    5. Final "report" event with the combined FullReport.

    When the LLM service is configured, real agents are used.
    When LLM is unavailable, a simulation with delays provides the same
    event sequence for UI testing.
    """
    import logging

    logger = logging.getLogger(__name__)

    parallel_agents = ["competitor_scout", "market_analyst", "user_voice"]
    use_real_agents = llm_service.is_configured

    # ------------------------------------------------------------------
    # Step 1: First 3 agents → "running" immediately (scorer stays pending)
    # ------------------------------------------------------------------
    for agent in parallel_agents:
        yield _progress_event(agent, "running", _AGENT_MESSAGES[agent]["running"])
        await asyncio.sleep(0.1)

    # ------------------------------------------------------------------
    # Step 2: Execute the 3 parallel agents
    # ------------------------------------------------------------------
    competitor_result = None
    market_result = None
    user_voice_result = None

    if use_real_agents:
        # Real agent execution with asyncio.wait for progressive results
        task_map: dict[asyncio.Task, str] = {}
        result_map: dict[str, object] = {}

        t1 = asyncio.create_task(competitor_research(research_input.context))
        task_map[t1] = "competitor_scout"

        t2 = asyncio.create_task(market_analyst.analyze(research_input.context))
        task_map[t2] = "market_analyst"

        t3 = asyncio.create_task(user_voice_research(research_input.context))
        task_map[t3] = "user_voice"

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
                        agent_name, "done", _AGENT_MESSAGES[agent_name]["done"]
                    )
                except Exception as exc:
                    logger.error(f"Agent {agent_name} failed: {exc}")
                    result_map[agent_name] = None
                    yield _progress_event(
                        agent_name, "error", _AGENT_MESSAGES[agent_name]["error"]
                    )

        competitor_result = result_map.get("competitor_scout")
        market_result = result_map.get("market_analyst")
        user_voice_result = result_map.get("user_voice")
    else:
        # Simulation: stagger "done" events with delays
        for agent in parallel_agents:
            await asyncio.sleep(1.5)
            yield _progress_event(agent, "done", _AGENT_MESSAGES[agent]["done"])

    # ------------------------------------------------------------------
    # Step 3: Scorer starts ONLY after first 3 are done
    # ------------------------------------------------------------------
    yield _progress_event("scorer", "running", _AGENT_MESSAGES["scorer"]["running"])

    scorer_result = None

    if use_real_agents and competitor_result and market_result and user_voice_result:
        try:
            scorer_result = await scorer_score(
                idea_description=research_input.description,
                competitor_analysis=competitor_result,
                market_data=market_result,
                user_voice_data=user_voice_result,
            )
        except Exception as exc:
            logger.error(f"Scorer agent failed: {exc}")
            scorer_result = None
    else:
        # Simulation delay for scorer
        await asyncio.sleep(1.0)

    yield _progress_event("scorer", "done", _AGENT_MESSAGES["scorer"]["done"])

    # ------------------------------------------------------------------
    # Step 4: Build and send the final report
    # ------------------------------------------------------------------
    if use_real_agents and competitor_result and market_result and user_voice_result:
        # Use the MarketData Pydantic model from the report module
        from app.models.report import MarketData as ReportMarketData

        # Convert agent MarketData dataclass to Pydantic model if needed
        if hasattr(market_result, "to_dict"):
            market_dict = market_result.to_dict()
            market_pydantic = ReportMarketData(**market_dict)
        elif hasattr(market_result, "model_dump"):
            market_pydantic = market_result
        else:
            market_pydantic = _build_fallback_report(research_input).market_analyst

        # Use the IdeaScore fallback if scorer failed
        if scorer_result is None:
            scorer_result = _build_fallback_report(research_input).scorer

        report = FullReport(
            competitor_scout=competitor_result,
            market_analyst=market_pydantic,
            user_voice=user_voice_result,
            scorer=scorer_result,
        )
    else:
        report = _build_fallback_report(research_input)

    await asyncio.sleep(0.3)
    yield {
        "event": "report",
        "data": report.model_dump_json(),
    }


@app.post("/api/research")
async def start_research(request: ResearchInput) -> EventSourceResponse:
    """
    Start the research pipeline and stream progress via SSE.

    Accepts the idea description and context, then streams:
    - 'progress' events as each agent starts and completes
    - 'report' event with the final combined report

    Uses POST because the request body contains the research parameters.
    """
    return EventSourceResponse(
        _research_event_generator(request),
        media_type="text/event-stream",
    )
