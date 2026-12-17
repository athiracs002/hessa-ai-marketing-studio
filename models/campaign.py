"""Pydantic data models for Campaigns and AI output schemas (MOD-04)."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import List, Literal, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

from models.content import CarouselSlide, ContentItem, ReelScript


class CampaignConfig(BaseModel):
    """User-configured campaign input specification."""

    product_id: str = Field(..., min_length=1)
    objective: Literal[
        "Brand awareness",
        "Product discovery",
        "Sales",
        "Boutique visits",
        "Collection launch",
    ]
    target_audience: str = Field(..., min_length=1)
    duration: Literal[3, 7, 14]
    language: Literal["English", "Arabic", "bilingual"]
    tone: Literal["Elegant", "Editorial", "Minimal", "Festive"]
    theme: Literal[
        "Product launch",
        "Seasonal campaign",
        "Craftsmanship",
        "Lifestyle",
        "Custom",
    ] = "Product launch"
    channel: Literal["Instagram"] = "Instagram"
    content_formats: List[Literal["Post", "Reel", "Story", "Carousel"]] = Field(
        default_factory=lambda: ["Post", "Reel", "Story", "Carousel"]
    )
    start_date: Optional[date] = None
    additional_instructions: str = ""

    @field_validator("target_audience")
    @classmethod
    def _validate_audience(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Target audience is required.")
        return cleaned


class AICalendarItemPayload(BaseModel):
    """Structured per-day item expected directly from the LLM."""

    day: int = Field(..., ge=1, le=14)
    format: Literal["Post", "Reel", "Story", "Carousel"]
    title: str = Field(..., min_length=1)
    objective: str = Field(..., min_length=1)
    caption_english: Optional[str] = None
    caption_arabic: Optional[str] = None
    hashtags: List[str] = Field(default_factory=list)
    visual_direction: str = Field(..., min_length=1)
    photography_direction: Optional[str] = None
    story_frames: Optional[List[str]] = None
    cta: str = Field(..., min_length=1)
    reel_script: Optional[ReelScript] = None
    carousel_slides: Optional[List[CarouselSlide]] = None


class AICampaignPayload(BaseModel):
    """Top-level structured JSON response expected from Gemini."""

    campaign_name: str = Field(..., min_length=1)
    strategy: str = Field(..., min_length=1)
    key_messages: List[str] = Field(..., min_length=1)
    recommended_formats: List[str] = Field(default_factory=list)
    cta_strategy: str = Field(default="Invite boutique visits and online product discovery.")
    recommended_kpis: List[str] = Field(default_factory=list)
    content_calendar: List[AICalendarItemPayload] = Field(..., min_length=1)


class Campaign(BaseModel):
    """Persisted session campaign entity matching SRS Section 7.2."""

    campaign_id: str = Field(default_factory=lambda: str(uuid4()))
    product_id: str
    product_name: str = ""
    product_url: str = ""
    campaign_name: str
    objective: str
    target_audience: str
    duration: Literal[3, 7, 14]
    language: Literal["English", "Arabic", "bilingual"]
    tone: str
    theme: str = "Product launch"
    channel: str = "Instagram"
    strategy: str
    key_messages: List[str] = Field(default_factory=list)
    recommended_formats: List[str] = Field(default_factory=list)
    cta_strategy: str = ""
    recommended_kpis: List[str] = Field(default_factory=list)
    content_items: List[ContentItem] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    generation_time: float = Field(default=0.0, ge=0.0)
    status: Literal["draft", "reviewed", "approved"] = "draft"
    is_sample_demo: bool = False
