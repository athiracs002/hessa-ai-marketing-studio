"""Prompt builder for single-item regeneration preserving campaign context (UC-04)."""

from __future__ import annotations

import json

from models.brand import BrandProfile
from models.campaign import Campaign
from models.content import ContentItem
from models.product import Product


def build_regeneration_prompt(
    brand: BrandProfile,
    product: Product,
    campaign: Campaign,
    item: ContentItem,
    revision_instructions: str,
) -> tuple[str, str]:
    """Construct prompt to revise one day's content item without disturbing other days."""
    system_instruction = (
        "You are an editorial luxury fashion strategist revising a single Instagram deliverable "
        "within an existing Hessa Falasi campaign."
    )
    user_prompt = f"""
Brand Tone: {brand.marketing_tone}
Prohibited Claims: {', '.join(brand.prohibited_claims)}

Verified Product:
{json.dumps(product.model_dump(mode="json"), ensure_ascii=False, indent=2)}

Campaign Context:
- Campaign Name: {campaign.campaign_name}
- Objective: {campaign.objective}
- Target Audience: {campaign.target_audience}
- Language Mode: {campaign.language}
- Tone: {campaign.tone}
- Strategy Summary: {campaign.strategy}

Item to Revise (Day {item.day_number}):
- Format: {item.content_format}
- Current Title: {item.content_title}
- Objective: {item.objective}
- Current English Caption: {item.caption_english}
- Current Arabic Caption: {item.caption_arabic}
- Current CTA: {item.call_to_action}
- Current Visual Direction: {item.visual_direction}

User Revision Instructions:
{revision_instructions or "Refresh the creative angle and copy while staying faithful to the product and brand tone."}

Return a single revised item for `day: {item.day_number}` and `format: "{item.content_format}"`.
Respect language mode `{campaign.language}` and never invent missing product attributes or discounts.
""".strip()
    return system_instruction, user_prompt
