"""Campaign generation service orchestrating prompt building, validation, and timing (MOD-04)."""

from __future__ import annotations

from datetime import timedelta
from typing import Optional

from core.constants import CAMPAIGN_DURATIONS
from models.brand import BrandProfile
from models.campaign import AICampaignPayload, Campaign, CampaignConfig
from models.content import ContentItem
from models.product import Product
from prompts.campaign_prompt import build_campaign_prompt
from services.ai_client import AIClientError, GeminiAIClient
from utils.timing import Timer


def generate_campaign(
    brand: BrandProfile,
    product: Optional[Product],
    config: CampaignConfig,
    ai_client: Optional[GeminiAIClient] = None,
) -> Campaign:
    """Generate a structured marketing campaign grounded in product and brand context (UC-01)."""
    if product is None:
        raise AIClientError("ERR-01", "Please select a product before generating a campaign.")
    if config.duration not in CAMPAIGN_DURATIONS:
        raise AIClientError("ERR-02", "Campaign duration must be 3, 7, or 14 days.")

    client = ai_client or GeminiAIClient()
    system_instruction, user_prompt = build_campaign_prompt(brand, product, config)

    with Timer() as timer:
        payload = client.generate_structured(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
            schema=AICampaignPayload,
        )

        # ERR-10: Enforce exact calendar duration match with one bounded correction attempt
        if len(payload.content_calendar) != config.duration:
            correction_prompt = (
                f"{user_prompt}\n\n"
                f"CRITICAL CALENDAR LENGTH CORRECTION: You returned {len(payload.content_calendar)} "
                f"items, but `content_calendar` MUST contain EXACTLY {config.duration} items "
                f"numbered day 1 through day {config.duration}."
            )
            payload = client.generate_structured(
                system_instruction=system_instruction,
                user_prompt=correction_prompt,
                schema=AICampaignPayload,
            )
            if len(payload.content_calendar) != config.duration:
                raise AIClientError(
                    "ERR-10",
                    f"AI returned {len(payload.content_calendar)} calendar items instead of {config.duration}.",
                )

    campaign = Campaign(
        product_id=product.product_id,
        product_name=product.product_name,
        product_url=product.product_url or "",
        campaign_name=payload.campaign_name,
        objective=config.objective,
        target_audience=config.target_audience,
        duration=config.duration,
        language=config.language,
        tone=config.tone,
        theme=config.theme,
        channel=config.channel,
        strategy=payload.strategy,
        key_messages=payload.key_messages,
        recommended_formats=payload.recommended_formats or list(config.content_formats),
        cta_strategy=payload.cta_strategy,
        recommended_kpis=payload.recommended_kpis,
        generation_time=timer.elapsed_seconds,
        status="draft",
    )

    items: list[ContentItem] = []
    for raw_item in sorted(payload.content_calendar, key=lambda x: x.day):
        pub_date = (
            config.start_date + timedelta(days=raw_item.day - 1)
            if config.start_date
            else None
        )
        items.append(
            ContentItem(
                campaign_id=campaign.campaign_id,
                day_number=raw_item.day,
                publishing_date=pub_date,
                content_format=raw_item.format,
                content_title=raw_item.title,
                objective=raw_item.objective,
                caption_english=raw_item.caption_english,
                caption_arabic=raw_item.caption_arabic,
                hashtags=raw_item.hashtags,
                call_to_action=raw_item.cta,
                visual_direction=raw_item.visual_direction,
                photography_direction=raw_item.photography_direction,
                story_frames=raw_item.story_frames,
                reel_script=raw_item.reel_script,
                carousel_slides=raw_item.carousel_slides,
                review_status="draft",
            )
        )

    campaign.content_items = items
    return campaign
