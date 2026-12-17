"""Pydantic data models for Content Items and Creative Briefs (MOD-05, MOD-06, MOD-07)."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import List, Literal, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator


class ReelScene(BaseModel):
    """Sequential scene instruction inside a Reel creative brief."""

    scene_number: int = Field(..., ge=1)
    duration_seconds: int = Field(default=3, ge=1, le=60)
    visual: str = Field(..., min_length=1)
    camera_direction: str = Field(default="Steady medium-close editorial framing")
    text_overlay: Optional[str] = None


class ReelScript(BaseModel):
    """Structured Instagram Reel brief matching SRS Section 4.6."""

    reel_title: str = Field(..., min_length=1)
    objective: str = Field(..., min_length=1)
    duration_seconds: int = Field(default=15, ge=5, le=120)
    hook: str = Field(..., min_length=1)
    scenes: List[ReelScene] = Field(default_factory=list)
    camera_direction: str = Field(default="Smooth editorial pan and fabric detail close-ups")
    text_overlays: List[str] = Field(default_factory=list)
    audio_direction: str = Field(default="Minimal ambient oud or soft contemporary instrumental")
    caption: Optional[str] = None
    cta: Optional[str] = None


class CarouselSlide(BaseModel):
    """Individual slide concept inside a Carousel post."""

    slide_number: int = Field(..., ge=1)
    headline: str = Field(..., min_length=1)
    visual_direction: str = Field(..., min_length=1)
    text_overlay: Optional[str] = None


class ContentItem(BaseModel):
    """Single scheduled marketing deliverable linked to a campaign day."""

    content_id: str = Field(default_factory=lambda: str(uuid4()))
    campaign_id: str = Field(default="")
    day_number: int = Field(..., ge=1, le=14)
    publishing_date: Optional[date] = None
    content_format: Literal["Post", "Reel", "Story", "Carousel"]
    content_title: str = Field(..., min_length=1)
    objective: str = Field(..., min_length=1)
    caption_english: Optional[str] = None
    caption_arabic: Optional[str] = None
    hashtags: List[str] = Field(default_factory=list)
    call_to_action: str = Field(..., min_length=1)
    visual_direction: str = Field(..., min_length=1)
    photography_direction: Optional[str] = None
    story_frames: Optional[List[str]] = None
    reel_script: Optional[ReelScript] = None
    carousel_slides: Optional[List[CarouselSlide]] = None
    alternative_captions: List[str] = Field(default_factory=list)
    review_status: Literal["draft", "reviewed", "approved"] = "draft"
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("content_title", "objective", "call_to_action", "visual_direction")
    @classmethod
    def _strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Required content field cannot be empty.")
        return cleaned

    @field_validator("hashtags", mode="before")
    @classmethod
    def _normalize_hashtags(cls, value: Optional[List[str]]) -> List[str]:
        if not value:
            return []
        normalized: List[str] = []
        for tag in value:
            clean = str(tag).strip()
            if not clean:
                continue
            if not clean.startswith("#"):
                clean = f"#{clean}"
            normalized.append(clean)
        return normalized
