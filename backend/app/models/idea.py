"""
Pydantic models for idea analysis request/response.

Defines IdeaInput (analyze-idea request body), ContextData (extracted context),
ClarifyingQuestion, and AnalyzeIdeaResponse.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class IdeaInput(BaseModel):
    """Request body for POST /api/analyze-idea.

    The user submits a startup idea description (minimum 10 characters).
    """

    description: str = Field(
        ...,
        min_length=10,
        description="Startup idea description (minimum 10 characters)",
        examples=["AI-сервис для автоматизации тестирования мобильных приложений"],
    )


class ContextData(BaseModel):
    """Structured context extracted from the startup idea by the LLM.

    All fields are optional — null means the LLM could not determine
    the value from the idea description alone.
    """

    problem: str | None = Field(
        default=None,
        description="The core problem the startup idea addresses",
    )
    solution: str | None = Field(
        default=None,
        description="The proposed solution approach",
    )
    customer_type: Literal["b2b", "b2c", "both"] | None = Field(
        default=None,
        description="Target customer segment: b2b, b2c, both, or null if unknown",
    )

    @field_validator("customer_type", mode="before")
    @classmethod
    def normalize_customer_type(cls, v: str | None) -> str | None:
        """Accept display labels from the UI and normalize to machine values."""
        if v is None:
            return None
        label_map = {
            "b2b (бизнесы)": "b2b",
            "b2c (потребители)": "b2c",
            "оба": "both",
        }
        return label_map.get(v.lower().strip(), v)

    industry: str | None = Field(
        default=None,
        description="Industry or market vertical (e.g., 'SaaS', 'FinTech', 'EdTech')",
    )
    geography: str | None = Field(
        default=None,
        description="Target geography (e.g., 'russia_cis', 'global', 'specific')",
    )


class ClarifyingQuestion(BaseModel):
    """A clarifying question generated when a context field is null."""

    field: str = Field(
        ...,
        description="The ContextData field this question is about",
    )
    question: str = Field(
        ...,
        description="The question text in Russian",
    )
    options: list[str] = Field(
        ...,
        description="Possible answer options for the user to choose from",
    )


class AnalyzeIdeaResponse(BaseModel):
    """Response body from POST /api/analyze-idea.

    Contains extracted context, a summary, and clarifying questions
    for any fields the LLM could not determine.
    """

    context: ContextData
    summary: str = Field(
        ...,
        description="Summary of the idea in Russian",
    )
    questions: list[ClarifyingQuestion] = Field(
        default_factory=list,
        max_length=3,
        description="Clarifying questions for undetermined context fields (0-3 items)",
    )
