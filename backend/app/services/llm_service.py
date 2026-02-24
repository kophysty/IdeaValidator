"""
LLM Service - Anthropic Claude API Wrapper.

Provides async functions to interact with the Claude API for:
- Context extraction from startup idea descriptions
- Research synthesis from collected data
- Scoring and recommendations
- General-purpose LLM calls with system prompt and user message

Uses the Anthropic Python SDK with async client for non-blocking calls.
"""

from __future__ import annotations

import json
import logging
from typing import Any

import anthropic

from app.config import settings
from app.models.idea import (
    AnalyzeIdeaResponse,
    ClarifyingQuestion,
    ContextData,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Context extraction prompt constants
# ---------------------------------------------------------------------------

CONTEXT_EXTRACTION_SYSTEM_PROMPT = """\
Ты — AI-ассистент для валидации стартап-идей. Твоя задача — проанализировать описание идеи \
и извлечь из него структурированный контекст.

## Что нужно извлечь

Из текста описания идеи определи 5 полей:

1. **problem** (string | null) — Какую проблему решает стартап? Опиши кратко на русском, 1-2 предложения.
2. **solution** (string | null) — Какое решение предлагается? Опиши кратко на русском, 1-2 предложения.
3. **customer_type** (string | null) — Тип клиента. Строго одно из значений: "b2b", "b2c", "both", или null.
4. **industry** (string | null) — Отрасль/вертикаль (например: "SaaS", "FinTech", "EdTech", "HealthTech", "E-commerce"). На английском.
5. **geography** (string | null) — Целевой рынок. Строго одно из значений: "russia_cis", "global", "specific", или null.

## Правила

- Если ты НЕ МОЖЕШЬ определить значение поля из текста — ставь null.
- НЕ придумывай то, чего нет в описании. Лучше поставить null, чем угадывать.
- customer_type может быть ТОЛЬКО: "b2b", "b2c", "both", или null.
- geography может быть ТОЛЬКО: "russia_cis", "global", "specific", или null.

## Summary (обязательно)

Напиши краткое резюме на русском (1-2 предложения), начинающееся с "Вы предлагаете..." или "Ваша идея — ..." \
Это будет показано пользователю как подтверждение: "Мы поняли вашу идею так: [summary]".

## Уточняющие вопросы

Для КАЖДОГО поля, которое ты поставил null, сгенерируй один уточняющий вопрос на русском. \
К каждому вопросу предложи 3-5 вариантов ответа.

Максимум 3 вопроса (приоритет: industry > customer_type > geography > solution > problem).

## Формат ответа (СТРОГО JSON)

{
  "context": {
    "problem": "<string или null>",
    "solution": "<string или null>",
    "customer_type": "<b2b|b2c|both или null>",
    "industry": "<string или null>",
    "geography": "<russia_cis|global|specific или null>"
  },
  "summary": "<string на русском>",
  "questions": [
    {
      "field": "<имя поля из context>",
      "question": "<вопрос на русском>",
      "options": ["вариант1", "вариант2", "вариант3"]
    }
  ]
}
"""


# ---------------------------------------------------------------------------
# Scoring prompt constants
# ---------------------------------------------------------------------------

SCORER_SYSTEM_PROMPT = """\
Ты — эксперт по оценке стартап-идей. Ты получаешь результаты исследования от трёх агентов:
1. Competitor Scout — анализ конкурентов (компании, сильные/слабые стороны, возможности).
2. Market Analyst — рыночные данные (TAM/SAM/SOM, CAGR, стадия рынка, источники).
3. User Voice — голос пользователей (обсуждения Reddit/HN, болевые точки, возможности).

Твоя задача: проанализировать все эти данные и дать ВЗВЕШЕННУЮ оценку идеи.

## Правила оценки

Общий балл (total) — это ВЗВЕШЕННАЯ оценка от 0 до 100:
- Рыночный потенциал (вес 25%): размер рынка, рост, стадия
- Уровень конкуренции (вес 20%): количество конкурентов, их сила, входные барьеры
  (ОБРАТНАЯ шкала: меньше конкуренции = выше балл)
- Реализуемость (вес 20%): техническая сложность, доступность ресурсов
- Тайминг (вес 20%): своевременность, тренды, готовность рынка
- Уникальность (вес 15%): дифференциация, уникальное ценностное предложение

Для КАЖДОЙ категории дай балл 0-100 и краткий комментарий на русском.

## Рекомендации
Дай ровно 3 КОНКРЕТНЫХ, действенных рекомендации (на русском).
Не общие фразы, а конкретные шаги, основанные на данных исследования.

## Риски
Укажи 2-3 ключевых риска (на русском), основанных на реальных данных.

## Startup Wisdom
Придумай остроумную шутку или метафору на русском языке, связанную с конкретными результатами анализа этой идеи. Не используй общеизвестные стартап-цитаты — будь оригинальным и привяжи шутку к конкретике (конкуренты, рынок, ниша).

## Формат ответа (СТРОГО JSON)
{
  "total": <number 0-100>,
  "categories": [
    {"name": "Рыночный потенциал", "score": <0-100>, "comment": "<string>"},
    {"name": "Уровень конкуренции", "score": <0-100>, "comment": "<string>"},
    {"name": "Реализуемость", "score": <0-100>, "comment": "<string>"},
    {"name": "Тайминг", "score": <0-100>, "comment": "<string>"},
    {"name": "Уникальность", "score": <0-100>, "comment": "<string>"}
  ],
  "recommendations": ["<string>", "<string>", "<string>"],
  "risks": ["<string>", "<string>"],
  "startup_wisdom": "<string>"
}
"""


def _build_scorer_user_message(
    idea_description: str,
    competitor_data: dict[str, Any],
    market_data: dict[str, Any],
    user_voice_data: dict[str, Any],
) -> str:
    """Build the user message for the scorer prompt with all research data."""
    parts = [
        "## Идея стартапа",
        idea_description,
        "",
        "## Результаты исследования",
        "",
        "### 1. Анализ конкурентов (Competitor Scout)",
        json.dumps(competitor_data, ensure_ascii=False, indent=2),
        "",
        "### 2. Рыночные данные (Market Analyst)",
        json.dumps(market_data, ensure_ascii=False, indent=2),
        "",
        "### 3. Голос пользователей (User Voice)",
        json.dumps(user_voice_data, ensure_ascii=False, indent=2),
        "",
        "Проанализируй все данные и дай взвешенную оценку в формате JSON.",
    ]
    return "\n".join(parts)


class LLMServiceError(Exception):
    """Base exception for LLM service errors."""

    pass


class LLMServiceConfigError(LLMServiceError):
    """Raised when the LLM service is not properly configured."""

    pass


class LLMServiceAPIError(LLMServiceError):
    """Raised when the Claude API returns an error."""

    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class LLMService:
    """
    Async wrapper around the Anthropic Claude API.

    Initializes the Anthropic async client using the API key from config.
    Provides a reusable `call` method for sending prompts to Claude and
    receiving text responses.
    """

    def __init__(self) -> None:
        """
        Initialize the LLM service.

        Creates the Anthropic async client using the API key from settings.
        The client is lazily validated — actual API calls will fail if the
        key is invalid, but the service can be instantiated without a valid key
        to allow health checks and other non-LLM functionality to work.
        """
        self._model: str = settings.ANTHROPIC_MODEL
        self._client: anthropic.AsyncAnthropic | None = None

        if settings.has_anthropic_key:
            self._client = anthropic.AsyncAnthropic(
                api_key=settings.ANTHROPIC_API_KEY,
            )
            logger.info(
                f"LLM service initialized with model: {self._model}"
            )
        else:
            logger.warning(
                "LLM service created without valid API key. "
                "API calls will fail until ANTHROPIC_API_KEY is configured."
            )

    @property
    def is_configured(self) -> bool:
        """Check if the LLM service has a valid API key configured."""
        return self._client is not None and settings.has_anthropic_key

    @property
    def model(self) -> str:
        """Return the model name being used."""
        return self._model

    def _ensure_configured(self) -> None:
        """Raise an error if the service is not configured."""
        if not self.is_configured:
            raise LLMServiceConfigError(
                "LLM service is not configured. "
                "Please set ANTHROPIC_API_KEY in backend/.env"
            )

    async def call(
        self,
        *,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 4096,
        temperature: float = 0.7,
    ) -> str:
        """
        Call the Claude API with a system prompt and user message.

        This is the primary reusable function for all LLM interactions.
        It sends a single user message with a system prompt and returns
        the assistant's text response.

        Args:
            system_prompt: The system prompt that sets Claude's behavior.
            user_message: The user's message/query to send to Claude.
            max_tokens: Maximum tokens in the response. Defaults to 4096.
            temperature: Sampling temperature (0.0-1.0). Defaults to 0.7.

        Returns:
            The text content of Claude's response.

        Raises:
            LLMServiceConfigError: If the API key is not configured.
            LLMServiceAPIError: If the Claude API returns an error.
            LLMServiceError: For unexpected errors.
        """
        self._ensure_configured()
        assert self._client is not None  # guaranteed by _ensure_configured

        logger.info(
            f"Calling Claude API (model={self._model}, "
            f"max_tokens={max_tokens}, temperature={temperature})"
        )
        logger.debug(
            f"System prompt length: {len(system_prompt)} chars, "
            f"User message length: {len(user_message)} chars"
        )

        try:
            response = await self._client.messages.create(
                model=self._model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_prompt,
                messages=[
                    {"role": "user", "content": user_message},
                ],
            )

            # Extract text from the response content blocks
            text_parts: list[str] = []
            for block in response.content:
                if block.type == "text":
                    text_parts.append(block.text)

            result = "\n".join(text_parts)

            logger.info(
                f"Claude API response received "
                f"(input_tokens={response.usage.input_tokens}, "
                f"output_tokens={response.usage.output_tokens}, "
                f"stop_reason={response.stop_reason})"
            )

            return result

        except anthropic.AuthenticationError as e:
            logger.error(f"Claude API authentication failed: {e}")
            raise LLMServiceAPIError(
                "Authentication failed. Please check your ANTHROPIC_API_KEY.",
                status_code=401,
            ) from e

        except anthropic.RateLimitError as e:
            logger.error(f"Claude API rate limit exceeded: {e}")
            raise LLMServiceAPIError(
                "Rate limit exceeded. Please try again in a moment.",
                status_code=429,
            ) from e

        except anthropic.BadRequestError as e:
            logger.error(f"Claude API bad request: {e}")
            raise LLMServiceAPIError(
                f"Bad request to Claude API: {e}",
                status_code=400,
            ) from e

        except anthropic.APIStatusError as e:
            logger.error(
                f"Claude API error (status={e.status_code}): {e.message}"
            )
            raise LLMServiceAPIError(
                f"Claude API error: {e.message}",
                status_code=e.status_code,
            ) from e

        except anthropic.APIConnectionError as e:
            logger.error(f"Claude API connection error: {e}")
            raise LLMServiceAPIError(
                "Failed to connect to Claude API. Please check your internet connection.",
            ) from e

        except Exception as e:
            logger.error(f"Unexpected error calling Claude API: {e}")
            raise LLMServiceError(
                f"Unexpected error in LLM service: {e}"
            ) from e

    async def call_with_json(
        self,
        *,
        system_prompt: str,
        user_message: str,
        max_tokens: int = 4096,
        temperature: float = 0.3,
    ) -> str:
        """
        Call Claude API expecting a JSON response.

        Uses a lower default temperature (0.3) for more deterministic
        structured output. Appends an instruction to the system prompt
        to return valid JSON.

        Args:
            system_prompt: The system prompt that sets Claude's behavior.
            user_message: The user's message/query to send to Claude.
            max_tokens: Maximum tokens in the response. Defaults to 4096.
            temperature: Sampling temperature. Defaults to 0.3 for JSON.

        Returns:
            The text content of Claude's response (should be valid JSON).

        Raises:
            Same exceptions as `call()`.
        """
        json_system_prompt = (
            f"{system_prompt}\n\n"
            "IMPORTANT: You MUST respond with valid JSON only. "
            "Do not include any text before or after the JSON. "
            "Do not use markdown code blocks."
        )

        return await self.call(
            system_prompt=json_system_prompt,
            user_message=user_message,
            max_tokens=max_tokens,
            temperature=temperature,
        )

    async def extract_context(
        self,
        *,
        idea_description: str,
    ) -> AnalyzeIdeaResponse:
        """
        Extract structured context from a startup idea description.

        Calls Claude to analyze the idea text and extract:
        - problem, solution, customer_type, industry, geography
        - A summary in Russian
        - 0-3 clarifying questions for any null fields

        Args:
            idea_description: The startup idea text (min 10 chars).

        Returns:
            An AnalyzeIdeaResponse with context, summary, and questions.

        Raises:
            LLMServiceConfigError: If the API key is not configured.
            LLMServiceAPIError: If the Claude API returns an error.
            LLMServiceError: For unexpected errors or JSON parsing failures.
        """
        logger.info(
            "Extracting context from idea description "
            f"({len(idea_description)} chars)..."
        )

        raw_json = await self.call_with_json(
            system_prompt=CONTEXT_EXTRACTION_SYSTEM_PROMPT,
            user_message=idea_description,
            max_tokens=2048,
            temperature=0.3,
        )

        # Strip potential markdown code fences from response
        cleaned = raw_json.strip()
        if cleaned.startswith("```"):
            # Remove opening fence (```json or ```)
            first_newline = cleaned.index("\n")
            cleaned = cleaned[first_newline + 1 :]
        if cleaned.endswith("```"):
            cleaned = cleaned[: -3]
        cleaned = cleaned.strip()

        # Parse JSON
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse context extraction JSON: {e}")
            logger.debug(f"Raw response: {raw_json[:500]}")
            raise LLMServiceError(
                f"Failed to parse context extraction response as JSON: {e}"
            ) from e

        # Build ContextData from parsed JSON
        try:
            ctx_raw = data.get("context", {})

            # Validate customer_type value
            customer_type_val = ctx_raw.get("customer_type")
            if customer_type_val not in ("b2b", "b2c", "both", None):
                logger.warning(
                    f"Invalid customer_type '{customer_type_val}', setting to null"
                )
                customer_type_val = None

            # Validate geography value
            geography_val = ctx_raw.get("geography")
            if geography_val not in ("russia_cis", "global", "specific", None):
                logger.warning(
                    f"Invalid geography '{geography_val}', setting to null"
                )
                geography_val = None

            context = ContextData(
                problem=ctx_raw.get("problem"),
                solution=ctx_raw.get("solution"),
                customer_type=customer_type_val,
                industry=ctx_raw.get("industry"),
                geography=geography_val,
            )

            # Extract summary (must be in Russian)
            summary = str(data.get("summary", f"Анализируем вашу идею: {idea_description[:100]}"))

            # Extract clarifying questions (0-3 max)
            raw_questions = data.get("questions", [])
            questions: list[ClarifyingQuestion] = []
            for q_data in raw_questions[:3]:
                field = str(q_data.get("field", ""))
                question_text = str(q_data.get("question", ""))
                options = [str(o) for o in q_data.get("options", [])]

                # Only include questions for fields that are actually null
                context_dict = context.model_dump()
                if field in context_dict and context_dict[field] is None and question_text:
                    questions.append(
                        ClarifyingQuestion(
                            field=field,
                            question=question_text,
                            options=options if options else ["Не указано"],
                        )
                    )

            response = AnalyzeIdeaResponse(
                context=context,
                summary=summary,
                questions=questions,
            )

            logger.info(
                f"Context extraction complete: "
                f"{sum(1 for v in context.model_dump().values() if v is not None)}/5 "
                f"fields extracted, {len(questions)} questions generated"
            )

            return response

        except (KeyError, TypeError, ValueError) as e:
            logger.error(f"Failed to build AnalyzeIdeaResponse from data: {e}")
            logger.debug(f"Parsed data: {data}")
            raise LLMServiceError(
                f"Failed to build context extraction response: {e}"
            ) from e

    async def score_idea(
        self,
        *,
        idea_description: str,
        competitor_data: dict[str, Any],
        market_data: dict[str, Any],
        user_voice_data: dict[str, Any],
    ) -> "IdeaScore":
        """
        Score a startup idea based on research results from all 3 agents.

        Given competitor analysis, market data, and user voice data, calls
        Claude to generate:
        - A total score 0-100 (weighted across 5 categories)
        - 5 subcategory scores with comments
        - 3 actionable recommendations in Russian
        - 2-3 risks in Russian
        - A witty startup joke/metaphor in Russian

        Args:
            idea_description: The original startup idea text.
            competitor_data: Dict from CompetitorAnalysis (competitors, opportunity, etc.).
            market_data: Dict from MarketData (TAM, SAM, SOM, CAGR, stage, sources).
            user_voice_data: Dict from UserVoiceData (items, pain_points, opportunities).

        Returns:
            An IdeaScore Pydantic model with the scoring results.

        Raises:
            LLMServiceConfigError: If the API key is not configured.
            LLMServiceAPIError: If the Claude API returns an error.
            LLMServiceError: For unexpected errors or JSON parsing failures.
        """
        from app.models.report import IdeaScore, ScoreCategory

        logger.info("Scoring idea based on research results...")

        user_message = _build_scorer_user_message(
            idea_description=idea_description,
            competitor_data=competitor_data,
            market_data=market_data,
            user_voice_data=user_voice_data,
        )

        raw_json = await self.call_with_json(
            system_prompt=SCORER_SYSTEM_PROMPT,
            user_message=user_message,
            max_tokens=2048,
            temperature=0.4,
        )

        # Parse the JSON response
        try:
            data = json.loads(raw_json)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse scorer JSON response: {e}")
            logger.debug(f"Raw response: {raw_json[:500]}")
            raise LLMServiceError(
                f"Failed to parse scoring response as JSON: {e}"
            ) from e

        # Validate and build the IdeaScore model
        try:
            # Ensure total is within 0-100
            total = max(0, min(100, int(data.get("total", 50))))

            # Parse categories (expect exactly 5)
            raw_categories = data.get("categories", [])
            categories: list[ScoreCategory] = []
            expected_names = [
                "Рыночный потенциал",
                "Уровень конкуренции",
                "Реализуемость",
                "Тайминг",
                "Уникальность",
            ]
            for i, cat_data in enumerate(raw_categories[:5]):
                name = cat_data.get("name", expected_names[i] if i < len(expected_names) else f"Категория {i+1}")
                score = max(0, min(100, int(cat_data.get("score", 50))))
                comment = str(cat_data.get("comment", ""))
                categories.append(
                    ScoreCategory(name=name, score=score, comment=comment)
                )

            # Fill missing categories with defaults if less than 5 returned
            while len(categories) < 5:
                idx = len(categories)
                categories.append(
                    ScoreCategory(
                        name=expected_names[idx],
                        score=50,
                        comment="Недостаточно данных для оценки",
                    )
                )

            # Parse recommendations (expect exactly 3)
            raw_recommendations = data.get("recommendations", [])
            recommendations = [str(r) for r in raw_recommendations[:3]]
            while len(recommendations) < 3:
                recommendations.append("Требуется дополнительное исследование")

            # Parse risks (expect 2-3)
            raw_risks = data.get("risks", [])
            risks = [str(r) for r in raw_risks[:3]]
            if len(risks) < 2:
                risks.append("Недостаточно данных для полной оценки рисков")

            # Parse startup wisdom
            startup_wisdom = str(
                data.get("startup_wisdom", "Каждый стартап — это эксперимент с неизвестным результатом.")
            )

            idea_score = IdeaScore(
                total=total,
                categories=categories,
                recommendations=recommendations,
                risks=risks,
                startup_wisdom=startup_wisdom,
            )

            logger.info(
                f"Idea scored successfully: total={total}, "
                f"categories={len(categories)}, "
                f"recommendations={len(recommendations)}, "
                f"risks={len(risks)}"
            )

            return idea_score

        except (KeyError, TypeError, ValueError) as e:
            logger.error(f"Failed to build IdeaScore from response data: {e}")
            logger.debug(f"Parsed data: {data}")
            raise LLMServiceError(
                f"Failed to build scoring model from response: {e}"
            ) from e


# Module-level singleton instance
llm_service = LLMService()
