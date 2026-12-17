"""Prompt builder for AI Creative Studio briefs (MOD-06)."""

from __future__ import annotations

import json

from models.brand import BrandProfile
from models.content import ContentItem
from models.product import Product


def build_creative_brief_prompt(
    brand: BrandProfile,
    product: Product,
    item: ContentItem,
    designer_notes: str = "",
) -> tuple[str, str]:
    """Construct prompt to generate or enrich actionable creative direction."""
    system_instruction = (
        "You are a luxury fashion creative director creating production-ready visual briefs "
        "for Hessa Falasi Boutique (Dubai Design District)."
    )
    user_prompt = f"""
Brand Aesthetics: {brand.communication_style}; Personality: {', '.join(brand.brand_personality)}
Verified Product:
{json.dumps(product.model_dump(mode="json"), ensure_ascii=False, indent=2)}

Target Deliverable:
- Format: {item.content_format}
- Title: {item.content_title}
- Objective: {item.objective}
- Existing Caption: {item.caption_english or item.caption_arabic or ""}
- Designer Notes: {designer_notes or "None"}

Provide a detailed, practical production brief:
- `visual_direction`: Overall artistic & lighting direction
- `photography_direction`: Lens, framing, palette, and backdrop notes
- `reel_script` (if Reel or requested): Full title, objective, duration_seconds, hook, 3-5 sequential scenes, camera_direction, text_overlays, audio_direction, caption, cta
- `carousel_slides` (if Carousel): 3-5 sequential slide concepts
- `story_frames` (if Story): 3 sequential vertical Story frame instructions
Ground every visual claim strictly in verified product details; do not invent fabric or colour if null.
""".strip()
    return system_instruction, user_prompt
