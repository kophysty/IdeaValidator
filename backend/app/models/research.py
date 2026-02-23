"""
Pydantic models for research request/response.

Defines ResearchInput (the request body sent to start research),
and agent result models for the 4 research agents.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.idea import ContextData


class ResearchInput(BaseModel):
    """Request body for starting the research pipeline.

    Contains the original idea description plus the extracted/confirmed
    context from the smart-questions step.
    """

    description: str = Field(
        ...,
        description="The original startup idea description",
    )
    context: ContextData = Field(
        ...,
        description="Extracted and user-confirmed context about the idea",
    )
