"""Pydantic data model for Brand Quality Checker evaluations (MOD-08)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List
from uuid import uuid4

from pydantic import BaseModel, Field

from core.constants import QUALITY_WEIGHTS


class QualityReview(BaseModel):
    """Quality scoring and deterministic validation output (Section 7.4)."""

    review_id: str = Field(default_factory=lambda: str(uuid4()))
    content_id: str
    factual_score: float = Field(..., ge=0.0, le=100.0)
    brand_score: float = Field(..., ge=0.0, le=100.0)
    language_score: float = Field(..., ge=0.0, le=100.0)
    relevance_score: float = Field(..., ge=0.0, le=100.0)
    completeness_score: float = Field(..., ge=0.0, le=100.0)
    overall_score: float = Field(default=0.0, ge=0.0, le=100.0)
    flagged_claims: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    critical_error: bool = False
    human_approved: bool = False
    reviewed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def compute_overall_score(self) -> float:
        """Calculate weighted quality score Q = 0.30F + 0.25B + 0.20L + 0.15R + 0.10C."""
        score = (
            QUALITY_WEIGHTS["factual"] * self.factual_score
            + QUALITY_WEIGHTS["brand"] * self.brand_score
            + QUALITY_WEIGHTS["language"] * self.language_score
            + QUALITY_WEIGHTS["relevance"] * self.relevance_score
            + QUALITY_WEIGHTS["completeness"] * self.completeness_score
        )
        self.overall_score = round(score, 2)
        return self.overall_score

    @property
    def interpretation(self) -> str:
        """Human-readable quality band overridden by critical factual errors."""
        if self.critical_error:
            return "Critical factual error — correction required before approval"
        if self.overall_score >= 90:
            return "Recommended for human approval"
        if self.overall_score >= 75:
            return "Minor revisions suggested"
        if self.overall_score >= 60:
            return "Significant revisions required"
        return "Regeneration recommended"
