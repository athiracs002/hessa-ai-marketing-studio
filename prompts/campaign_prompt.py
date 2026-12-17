"""Prompt builder for full AI campaign & calendar generation (MOD-04)."""

from __future__ import annotations

import json

from models.brand import BrandProfile
from models.campaign import CampaignConfig
from models.product import Product


SYSTEM_ROLE = (
    "You are an editorial luxury fashion marketing strategist specializing in modest fashion "
    "for Hessa Falasi Boutique in Dubai (UAE) and the GCC. Produce refined, understated, "
    "culturally fluent marketing strategies and Instagram deliverables strictly grounded in "
    "the supplied brand profile and verified product attributes."
)


def build_campaign_prompt(
    brand: BrandProfile,
    product: Product,
    config: CampaignConfig,
) -> tuple[str, str]:
    """Construct (system_instruction, user_prompt) for structured campaign generation."""
    language_rule = {
        "bilingual": (
            "Generate BOTH `caption_english` and `caption_arabic` for every calendar item. "
            "Both captions must convey an equivalent luxury editorial message."
        ),
        "English": "Generate `caption_english` for every item and set `caption_arabic` to null.",
        "Arabic": "Generate `caption_arabic` for every item and set `caption_english` to null.",
    }[config.language]

    formats_str = ", ".join(config.content_formats) if config.content_formats else "Post, Reel, Story, Carousel"

    user_prompt = f"""
### BRAND CONTEXT
{json.dumps(brand.model_dump(mode="json"), ensure_ascii=False, indent=2)}

### VERIFIED PRODUCT FACTS (GROUND TRUTH)
{json.dumps(product.model_dump(mode="json"), ensure_ascii=False, indent=2)}

### CAMPAIGN REQUIREMENTS
- Objective: {config.objective}
- Target Audience: {config.target_audience}
- Duration (exact number of daily items required): {config.duration}
- Language Mode: {config.language} -> {language_rule}
- Marketing Tone: {config.tone}
- Campaign Theme: {config.theme}
- Channel: {config.channel}
- Allowed Content Formats: {formats_str}
- Additional Instructions: {config.additional_instructions or "None"}

### STRICT GROUNDING & COMPLIANCE RULES
1. NEVER invent, guess, or fabricate missing (`null`) product attributes (such as price, material, or colour). If `price` is null, do NOT mention a price.
2. If `price` is provided, cite ONLY the exact verified price and currency (`{product.price} {product.currency}`).
3. NEVER invent discounts, sales, percentage offers, promo codes, free shipping, or scarcity claims.
4. Return EXACTLY {config.duration} items in `content_calendar`, numbered sequentially `day: 1` through `day: {config.duration}`.
5. Every item MUST include a `title`, `objective`, `hashtags`, `cta`, and `visual_direction`.
6. For any item with `format == "Reel"`, populate `reel_script` with `reel_title`, `objective`, `duration_seconds`, `hook`, at least 3 sequential `scenes`, `camera_direction`, `text_overlays`, `audio_direction`, `caption`, and `cta`.
7. For any item with `format == "Carousel"`, populate `carousel_slides` with at least 3 sequential slides (`slide_number`, `headline`, `visual_direction`, `text_overlay`).
8. For any item with `format == "Story"`, populate `story_frames` with 3 concise sequential Story frame concepts.
9. Recommend organic KPIs only (e.g., product page visits, content saves, profile visits, boutique inquiries). Do not promise sales percentages or unproven optimal posting times.
""".strip()

    return SYSTEM_ROLE, user_prompt
