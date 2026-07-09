"""Pydantic models used across the project health pipeline."""

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator


class RagColor(str, Enum):
    """RAG status colors."""

    GREEN = "Green"
    AMBER = "Amber"
    RED = "Red"


class Sentiment(str, Enum):
    """Normalized stakeholder sentiment."""

    POSITIVE = "Positive"
    NEUTRAL = "Neutral"
    NEGATIVE = "Negative"
    UNKNOWN = "Unknown"


class ProjectTask(BaseModel):
    """A task or milestone row extracted from a project plan."""

    name: str
    owner: str | None = None
    status: str | None = None
    start_date: date | None = None
    finish_date: date | None = None
    completion_percent: float | None = Field(default=None, ge=0, le=100)
    comments: str | None = None
    schedule_variance_percent: float | None = None
    budget_planned: float | None = None
    budget_actual: float | None = None
    blocker: str | None = None
    risk: str | None = None
    is_milestone: bool = False
    is_critical: bool = False

    @field_validator("status", "blocker", "risk", mode="before")
    @classmethod
    def blank_to_none(cls, value: Any) -> Any:
        """Normalize empty strings to None."""

        if isinstance(value, str) and not value.strip():
            return None
        return value


class ProjectPlan(BaseModel):
    """Structured project data after parsing and normalization."""

    project_name: str
    owner: str | None = None
    tasks: list[ProjectTask] = Field(default_factory=list)
    source_file: str | None = None
    raw_metadata: dict[str, Any] = Field(default_factory=dict)


class MetricAssessment(BaseModel):
    """Assessment for one health metric."""

    name: str
    status: RagColor
    weight: float
    value: str
    reason: str
    missing: bool = False


class HealthAssessment(BaseModel):
    """Complete RAG output for a project."""

    project_name: str
    overall_status: RagColor
    weighted_score: float
    confidence_score: int
    metrics: list[MetricAssessment]
    reasoning: str
    risks: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    structured_data: ProjectPlan
