"""Creative Studio service for Reels, Stories, Carousels, and photography briefs (MOD-06)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from pydantic import BaseModel, Field

from models.brand import BrandProfile
from models.content import CarouselSlide, ContentItem, ReelScript
from models.product import Product
from prompts.creative_prompt import build_creative_brief_prompt
from services.ai_client import GeminiAIClient


class CreativeBriefPayload(BaseModel):
    """Structured creative direction response from Gemini."""

    visual_direction: str = Field(..., min_length=1)
    photography_direction: str = Field(..., min_length=1)
    reel_script: Optional[ReelScript] = None
    carousel_slides: Optional[List[CarouselSlide]] = None
    story_frames: Optional[List[str]] = None


def enrich_creative_brief(
    brand: BrandProfile,
    product: Product,
    item: ContentItem,
    designer_notes: str = "",
    ai_client: Optional[GeminiAIClient] = None,
) -> ContentItem:
    """Generate or refresh actionable visual, Reel, Story, and Carousel directions (FR-053–FR-061)."""
    client = ai_client or GeminiAIClient()
    system_instruction, user_prompt = build_creative_brief_prompt(
        brand=brand,
        product=product,
        item=item,
        designer_notes=designer_notes,
    )
    brief = client.generate_structured(
        system_instruction=system_instruction,
        user_prompt=user_prompt,
        schema=CreativeBriefPayload,
    )
    item.visual_direction = brief.visual_direction
    item.photography_direction = brief.photography_direction
    if brief.reel_script is not None:
        item.reel_script = brief.reel_script
    if brief.carousel_slides is not None:
        item.carousel_slides = brief.carousel_slides
    if brief.story_frames is not None:
        item.story_frames = brief.story_frames
    item.updated_at = datetime.now(timezone.utc)
    return item
