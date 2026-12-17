"""Content Studio service for caption variations and single-item regeneration (MOD-05)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional

from pydantic import BaseModel, Field

from models.brand import BrandProfile
from models.campaign import AICalendarItemPayload, Campaign
from models.content import ContentItem
from models.product import Product
from prompts.caption_prompt import build_caption_variations_prompt
from prompts.regeneration_prompt import build_regeneration_prompt
from services.ai_client import GeminiAIClient


class CaptionVariationsPayload(BaseModel):
    """Structured alternative caption variations."""

    english_variations: List[str] = Field(default_factory=list)
    arabic_variations: List[str] = Field(default_factory=list)


def generate_caption_variations(
    brand: BrandProfile,
    product: Product,
    item: ContentItem,
    length_style: str,
    language_mode: str,
    ai_client: Optional[GeminiAIClient] = None,
) -> CaptionVariationsPayload:
    """Generate short/standard/long-form caption alternatives preserving product context (FR-045–FR-047)."""
    client = ai_client or GeminiAIClient()
    system_instruction, user_prompt = build_caption_variations_prompt(
        brand=brand,
        product=product,
        item=item,
        length_style=length_style,
        language_mode=language_mode,
    )
    return client.generate_structured(
        system_instruction=system_instruction,
        user_prompt=user_prompt,
        schema=CaptionVariationsPayload,
    )


def regenerate_single_content_item(
    brand: BrandProfile,
    product: Product,
    campaign: Campaign,
    content_id: str,
    revision_instructions: str,
    ai_client: Optional[GeminiAIClient] = None,
) -> ContentItem:
    """Regenerate only the selected ContentItem while preserving all other items (FR-048, FR-052, UC-04)."""
    target_idx: Optional[int] = None
    for idx, item in enumerate(campaign.content_items):
        if item.content_id == content_id:
            target_idx = idx
            break

    if target_idx is None:
        raise ValueError("Selected content item not found in active campaign.")

    target = campaign.content_items[target_idx]
    client = ai_client or GeminiAIClient()
    system_instruction, user_prompt = build_regeneration_prompt(
        brand=brand,
        product=product,
        campaign=campaign,
        item=target,
        revision_instructions=revision_instructions,
    )
    revised = client.generate_structured(
        system_instruction=system_instruction,
        user_prompt=user_prompt,
        schema=AICalendarItemPayload,
    )

    updated = ContentItem(
        content_id=target.content_id,
        campaign_id=campaign.campaign_id,
        day_number=target.day_number,
        publishing_date=target.publishing_date,
        content_format=target.content_format,
        content_title=revised.title,
        objective=revised.objective,
        caption_english=revised.caption_english,
        caption_arabic=revised.caption_arabic,
        hashtags=revised.hashtags,
        call_to_action=revised.cta,
        visual_direction=revised.visual_direction,
        photography_direction=revised.photography_direction or target.photography_direction,
        story_frames=revised.story_frames or target.story_frames,
        reel_script=revised.reel_script or target.reel_script,
        carousel_slides=revised.carousel_slides or target.carousel_slides,
        review_status="draft",
        updated_at=datetime.now(timezone.utc),
    )
    campaign.content_items[target_idx] = updated
    return updated
