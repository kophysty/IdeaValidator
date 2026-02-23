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

import logging
from typing import Any

import anthropic

from app.config import settings

logger = logging.getLogger(__name__)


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


# Module-level singleton instance
llm_service = LLMService()
