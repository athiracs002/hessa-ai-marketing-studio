"""Calendar ordering, start date mapping, and single-item regeneration tests (TC-010, TC-011)."""

from __future__ import annotations

from datetime import date
import json
from types import SimpleNamespace

from core.config import DATA_DIR
from services.ai_client import GeminiAIClient
from services.calendar_service import apply_start_date, get_ordered_items, update_item_publishing_date
from services.content_service import regenerate_single_content_item
from utils.file_handler import load_brand_profile, load_products, load_sample_campaign


def test_apply_start_date_and_chronological_order() -> None:
    campaign = load_sample_campaign(DATA_DIR / "sample_campaign.json")
    campaign.content_items.reverse()
    apply_start_date(campaign, date(2026, 12, 20))
    ordered = get_ordered_items(campaign)
    assert [i.day_number for i in ordered] == [1, 2, 3]
    assert [i.publishing_date for i in ordered] == [
        date(2026, 12, 20),
        date(2026, 12, 21),
        date(2026, 12, 22),
    ]
    assert update_item_publishing_date(campaign, ordered[1].content_id, date(2026, 12, 25)) is True
    assert ordered[1].publishing_date == date(2026, 12, 25)


def test_tc010_regenerate_single_item_preserves_others() -> None:
    brand = load_brand_profile(DATA_DIR / "brand_profile.json")
    product = load_products(DATA_DIR / "products.json")[0]
    campaign = load_sample_campaign(DATA_DIR / "sample_campaign.json")

    day1_before = campaign.content_items[0].caption_english
    day3_before = campaign.content_items[2].caption_english
    target_id = campaign.content_items[1].content_id

    revised_json = json.dumps(
        {
            "day": 2,
            "format": "Carousel",
            "title": "Revised Architectural Detail",
            "objective": "Product discovery",
            "caption_english": "Freshly revised Day 2 English caption at 1,800 AED.",
            "caption_arabic": "نص محدث لليوم الثاني بسعر 1,800 درهم إماراتي.",
            "hashtags": ["#HessaFalasi"],
            "visual_direction": "Warm stone minimalism",
            "cta": "Discover at hessafalasi.com",
        },
        ensure_ascii=False,
    )
    sdk = SimpleNamespace(
        models=SimpleNamespace(generate_content=lambda **kw: SimpleNamespace(text=revised_json))
    )
    client = GeminiAIClient(sdk_client=sdk)

    updated = regenerate_single_content_item(
        brand=brand,
        product=product,
        campaign=campaign,
        content_id=target_id,
        revision_instructions="Focus on collar craftsmanship.",
        ai_client=client,
    )

    assert updated.content_title == "Revised Architectural Detail"
    assert campaign.content_items[0].caption_english == day1_before
    assert campaign.content_items[2].caption_english == day3_before
