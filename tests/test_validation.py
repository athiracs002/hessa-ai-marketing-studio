"""Validation, factual checking, and quality scoring tests (TC-012, TC-013, TC-017, TC-018)."""

from __future__ import annotations

from core.config import DATA_DIR
from models.content import ContentItem
from models.quality_review import QualityReview
from services.calendar_service import update_item_review_status
from services.validation_service import evaluate_content_item
from utils.file_handler import load_brand_profile, load_products, load_sample_campaign


def test_quality_formula_weights() -> None:
    review = QualityReview(
        content_id="c1",
        factual_score=100,
        brand_score=80,
        language_score=90,
        relevance_score=80,
        completeness_score=100,
    )
    score = review.compute_overall_score()
    # 0.30*100 + 0.25*80 + 0.20*90 + 0.15*80 + 0.10*100 = 30+20+18+12+10 = 90.0
    assert score == 90.0
    assert review.interpretation == "Recommended for human approval"


def test_tc012_flags_incorrect_price() -> None:
    brand = load_brand_profile(DATA_DIR / "brand_profile.json")
    product = load_products(DATA_DIR / "products.json")[0]  # HF001: 1800 AED
    item = ContentItem(
        day_number=1,
        content_format="Post",
        content_title="Dark Green Abaya",
        objective="Product discovery",
        caption_english="Now offered at 1200 AED online.",
        caption_arabic="متوفرة الآن بسعر 1200 درهم إماراتي.",
        hashtags=["#HessaFalasi"],
        call_to_action="Shop at hessafalasi.com",
        visual_direction="Editorial portrait",
    )
    review = evaluate_content_item(item, product, brand, "bilingual", use_ai_review=False)
    assert review.critical_error is True
    assert any("Incorrect price detected" in flag for flag in review.flagged_claims)


def test_tc013_flags_unsupported_discount() -> None:
    brand = load_brand_profile(DATA_DIR / "brand_profile.json")
    product = load_products(DATA_DIR / "products.json")[0]
    item = ContentItem(
        day_number=1,
        content_format="Post",
        content_title="Weekend Edit",
        objective="Sales",
        caption_english="Enjoy an exclusive 20% off flash sale on the V Notch Cross Collar Abaya.",
        caption_arabic="استمتعي بخصم حصري على عباية الياقة المتقاطعة.",
        hashtags=["#HessaFalasi"],
        call_to_action="Visit our boutique",
        visual_direction="Boutique display",
    )
    review = evaluate_content_item(item, product, brand, "bilingual", use_ai_review=False)
    assert review.critical_error is True
    assert any("Unsupported discount/promotional claim" in flag for flag in review.flagged_claims)


def test_err12_flags_missing_arabic_in_bilingual_mode() -> None:
    brand = load_brand_profile(DATA_DIR / "brand_profile.json")
    product = load_products(DATA_DIR / "products.json")[0]
    item = ContentItem(
        day_number=1,
        content_format="Post",
        content_title="Minimalist Elegance",
        objective="Brand awareness",
        caption_english="Discover refined tailoring at Dubai Design District.",
        caption_arabic=None,
        hashtags=["#HessaFalasi"],
        call_to_action="Explore online",
        visual_direction="Natural daylight",
    )
    review = evaluate_content_item(item, product, brand, "bilingual", use_ai_review=False)
    assert review.critical_error is True
    assert any("Missing Arabic caption" in flag for flag in review.flagged_claims)


def test_tc017_tc018_approval_gate_blocks_critical_errors_and_allows_valid() -> None:
    brand = load_brand_profile(DATA_DIR / "brand_profile.json")
    product = load_products(DATA_DIR / "products.json")[0]
    campaign = load_sample_campaign(DATA_DIR / "sample_campaign.json")
    first_item = campaign.content_items[0]

    # Valid item -> passes and approves when human_confirmed=True
    valid_review = evaluate_content_item(
        first_item, product, brand, campaign.language, campaign=campaign, use_ai_review=False
    )
    assert valid_review.critical_error is False
    ok, _ = update_item_review_status(
        campaign, first_item.content_id, "approved", review=valid_review, human_confirmed=True
    )
    assert ok is True
    assert first_item.review_status == "approved"

    # Introduce critical error -> blocks approval
    second_item = campaign.content_items[1]
    second_item.caption_english = "Flash sale 30% off now at 999 AED."
    bad_review = evaluate_content_item(
        second_item, product, brand, campaign.language, campaign=campaign, use_ai_review=False
    )
    assert bad_review.critical_error is True
    ok_bad, msg_bad = update_item_review_status(
        campaign, second_item.content_id, "approved", review=bad_review, human_confirmed=True
    )
    assert ok_bad is False
    assert "blocked" in msg_bad.lower()
    assert second_item.review_status != "approved"
