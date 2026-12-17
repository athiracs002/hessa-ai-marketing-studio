"""Prompt builder for caption variations & length tuning (MOD-05)."""

from __future__ import annotations

import json

from models.brand import BrandProfile
from models.content import ContentItem
from models.product import Product


def build_caption_variations_prompt(
    brand: BrandProfile,
    product: Product,
    item: ContentItem,
    length_style: str,
    language_mode: str,
) -> tuple[str, str]:
    """Construct prompt for short/standard/long-form caption alternatives."""
    system_instruction = (
        "You are a luxury modest-fashion copywriter for Hessa Falasi Boutique. "
        "Write refined, editorial Instagram captions grounded strictly in verified product facts."
    )
    user_prompt = f"""
Brand Tone: {brand.marketing_tone} ({', '.join(brand.brand_personality)})
Prohibited Claims: {', '.join(brand.prohibited_claims)}

Verified Product:
{json.dumps(product.model_dump(mode="json"), ensure_ascii=False, indent=2)}

Current Content Item:
- Title: {item.content_title}
- Format: {item.content_format}
- Objective: {item.objective}
- CTA: {item.call_to_action}

Task:
Generate 3 distinct caption variations with length style "{length_style}" in language mode "{language_mode}".
- Short: 1-2 crisp editorial sentences.
- Standard: 2-3 balanced editorial sentences with subtle storytelling.
- Long-form: 4-5 rich editorial sentences highlighting silhouette, craftsmanship, and boutique experience.
Never fabricate missing (`null`) attributes, prices, or discounts.
""".strip()
    return system_instruction, user_prompt
