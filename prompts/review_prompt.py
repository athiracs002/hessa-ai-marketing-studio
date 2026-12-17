"""Prompt builder for AI-assisted Brand Quality Checker evaluation (MOD-08)."""

from __future__ import annotations

import json

from models.brand import BrandProfile
from models.content import ContentItem
from models.product import Product


def build_review_prompt(
    brand: BrandProfile,
    product: Product,
    item: ContentItem,
    language_mode: str,
) -> tuple[str, str]:
    """Construct low-temperature evaluation prompt for brand tone, CTA, and bilingual equivalence."""
    system_instruction = (
        "You are a strict luxury fashion brand compliance & editorial reviewer. "
        "Score marketing deliverables objectively from 0 to 100 and flag unsupported claims."
    )
    user_prompt = f"""
Brand Profile:
{json.dumps(brand.model_dump(mode="json"), ensure_ascii=False, indent=2)}

Verified Product Ground Truth:
{json.dumps(product.model_dump(mode="json"), ensure_ascii=False, indent=2)}

Content Item Under Review:
- Language Mode: {language_mode}
- Format: {item.content_format}
- Title: {item.content_title}
- Objective: {item.objective}
- English Caption: {item.caption_english}
- Arabic Caption: {item.caption_arabic}
- Call to Action: {item.call_to_action}
- Visual Direction: {item.visual_direction}

Evaluate each dimension on a 0-100 integer/float scale:
- `factual_score`: Accuracy against verified product attributes (penalize any invented price, material, colour, or discount).
- `brand_score`: Alignment with Hessa Falasi's sophisticated, minimal, luxury editorial tone.
- `language_score`: Linguistic polish and semantic equivalence between English and Arabic (if bilingual).
- `relevance_score`: Alignment with the item's objective and CTA clarity.
- `completeness_score`: Presence of required copy, hashtags, CTA, and visual direction.
- `flagged_claims`: Specific unsupported claims or tone issues found (empty list if none).
- `recommendations`: Concrete actionable edits to improve quality.
""".strip()
    return system_instruction, user_prompt
