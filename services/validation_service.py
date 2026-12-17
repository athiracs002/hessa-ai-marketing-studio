"""Deterministic factual validation and AI-assisted Brand Quality Checker (MOD-08)."""

from __future__ import annotations

import math
from typing import Dict, List, Optional

from pydantic import BaseModel, Field

from core.config import AppConfig, get_config
from models.brand import BrandProfile
from models.campaign import Campaign
from models.content import ContentItem
from models.product import Product
from models.quality_review import QualityReview
from prompts.review_prompt import build_review_prompt
from utils.text_utils import (
    contains_arabic,
    extract_mentioned_prices,
    find_prohibited_promo_claims,
    find_unverified_urgency_claims,
)


class AIReviewPayload(BaseModel):
    """Structured evaluation response from Gemini."""

    factual_score: float = Field(..., ge=0.0, le=100.0)
    brand_score: float = Field(..., ge=0.0, le=100.0)
    language_score: float = Field(..., ge=0.0, le=100.0)
    relevance_score: float = Field(..., ge=0.0, le=100.0)
    completeness_score: float = Field(..., ge=0.0, le=100.0)
    flagged_claims: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)


def run_deterministic_checks(
    item: ContentItem,
    product: Product,
    language_mode: str,
    campaign: Optional[Campaign] = None,
) -> Dict[str, object]:
    """Run deterministic schema, price, promo, and bilingual completeness checks (FR-073–FR-077)."""
    critical_flags: List[str] = []
    warnings: List[str] = []
    recommendations: List[str] = []

    # 1. Required fields (FR-073)
    if not item.content_title.strip() or not item.objective.strip() or not item.call_to_action.strip():
        critical_flags.append("Missing required content field (title, objective, or CTA).")

    if not item.hashtags:
        warnings.append("No hashtags included.")
        recommendations.append("Add relevant luxury modest-fashion hashtags.")

    # 2. Campaign duration vs calendar length (FR-074)
    if campaign is not None and len(campaign.content_items) != campaign.duration:
        critical_flags.append(
            f"Calendar length mismatch: expected {campaign.duration} items, found {len(campaign.content_items)}."
        )

    # 3. Language completeness (ERR-12)
    if language_mode in {"English", "bilingual"} and not (item.caption_english and item.caption_english.strip()):
        critical_flags.append("Missing English caption required for selected language mode.")

    if language_mode in {"Arabic", "bilingual"}:
        if not (item.caption_arabic and item.caption_arabic.strip()):
            critical_flags.append("Missing Arabic caption required for bilingual/Arabic mode (ERR-12).")
        elif not contains_arabic(item.caption_arabic):
            critical_flags.append("Arabic caption field does not contain Arabic script.")

    combined_text = "\n".join(
        filter(
            None,
            [
                item.content_title,
                item.caption_english,
                item.caption_arabic,
                item.call_to_action,
                item.visual_direction,
            ],
        )
    )

    # 4. Price verification against verified product record (FR-075, TC-012)
    mentioned_prices = extract_mentioned_prices(combined_text)
    if mentioned_prices:
        if product.price is None:
            critical_flags.append(
                "Price mentioned in generated copy, but verified product price is unknown (null)."
            )
            recommendations.append("Remove fabricated price reference from caption.")
        else:
            for mentioned_val, mentioned_curr in mentioned_prices:
                if not math.isclose(mentioned_val, float(product.price), abs_tol=0.01):
                    critical_flags.append(
                        f"Incorrect price detected ({mentioned_val:g} {mentioned_curr}); "
                        f"verified price is {product.price:g} {product.currency}."
                    )
                    recommendations.append(
                        f"Correct price to verified {product.price:g} {product.currency}."
                    )

    # 5. Unsupported discounts and promotional claims (FR-077, TC-013, BR-003)
    promo_hits = find_prohibited_promo_claims(combined_text)
    if promo_hits:
        critical_flags.append(
            f"Unsupported discount/promotional claim detected: {', '.join(promo_hits)}."
        )
        recommendations.append("Remove unverified discount or promotional language.")

    # 6. Unverified urgency / scarcity claims (FR-076)
    urgency_hits = find_unverified_urgency_claims(combined_text)
    if urgency_hits:
        warnings.append(
            f"Potentially unsupported scarcity claim detected: {', '.join(urgency_hits)}."
        )
        recommendations.append("Replace urgency wording with verified availability language.")

    # 7. Product attribute grounding hints (FR-076)
    if product.material is None and any(
        fabric in combined_text.lower()
        for fabric in ("100% silk", "pure silk", "cashmere", "organza", "linen", "velvet", "chiffon")
    ):
        # Allow mentions if the fabric term already appears in the verified product name/description
        verified_corpus = f"{product.product_name} {product.description}".lower()
        unverified_fabrics = [
            f
            for f in ("100% silk", "pure silk", "cashmere", "organza", "linen", "velvet", "chiffon")
            if f in combined_text.lower() and f not in verified_corpus
        ]
        if unverified_fabrics:
            warnings.append(
                f"Potentially unsupported material claim ({', '.join(unverified_fabrics)}); product material is unverified."
            )
            recommendations.append("Remove or verify material references against the official listing.")

    return {
        "critical_flags": critical_flags,
        "warnings": warnings,
        "recommendations": recommendations,
        "has_critical_error": len(critical_flags) > 0,
    }


def evaluate_content_item(
    item: ContentItem,
    product: Product,
    brand: BrandProfile,
    language_mode: str,
    campaign: Optional[Campaign] = None,
    ai_client: object | None = None,
    use_ai_review: bool = True,
    config: Optional[AppConfig] = None,
) -> QualityReview:
    """Evaluate a content item combining deterministic rules and optional AI brand scoring."""
    det = run_deterministic_checks(item, product, language_mode, campaign=campaign)
    critical_flags: List[str] = list(det["critical_flags"])  # type: ignore[arg-type]
    warnings: List[str] = list(det["warnings"])  # type: ignore[arg-type]
    recommendations: List[str] = list(det["recommendations"])  # type: ignore[arg-type]
    has_critical: bool = bool(det["has_critical_error"])

    # Baseline deterministic scores
    factual_score = 40.0 if has_critical else (82.0 if warnings else 96.0)
    brand_score = 88.0 if not warnings else 78.0
    language_score = 92.0
    if language_mode == "bilingual" and not (
        item.caption_english and item.caption_arabic and contains_arabic(item.caption_arabic)
    ):
        language_score = 45.0
    relevance_score = 90.0 if item.call_to_action and item.objective else 65.0
    completeness_score = 95.0 if item.hashtags and item.visual_direction else 75.0

    if use_ai_review and ai_client is not None:
        cfg = config or get_config()
        system_instruction, user_prompt = build_review_prompt(brand, product, item, language_mode)
        try:
            ai_eval: AIReviewPayload = ai_client.generate_structured(  # type: ignore[attr-defined]
                system_instruction=system_instruction,
                user_prompt=user_prompt,
                schema=AIReviewPayload,
                temperature=cfg.evaluation_temperature,
            )
            # Never allow AI review to inflate factual score above deterministic ceiling on critical error
            factual_score = min(factual_score, ai_eval.factual_score) if has_critical else ai_eval.factual_score
            brand_score = ai_eval.brand_score
            language_score = ai_eval.language_score
            relevance_score = ai_eval.relevance_score
            completeness_score = ai_eval.completeness_score
            for claim in ai_eval.flagged_claims:
                if claim not in critical_flags and claim not in warnings:
                    warnings.append(claim)
            for rec in ai_eval.recommendations:
                if rec not in recommendations:
                    recommendations.append(rec)
        except Exception:
            # Advisory AI review failure gracefully falls back to deterministic scoring
            recommendations.append("AI advisory brand evaluation unavailable; deterministic factual checks applied.")

    review = QualityReview(
        content_id=item.content_id,
        factual_score=round(factual_score, 1),
        brand_score=round(brand_score, 1),
        language_score=round(language_score, 1),
        relevance_score=round(relevance_score, 1),
        completeness_score=round(completeness_score, 1),
        flagged_claims=critical_flags + warnings,
        recommendations=recommendations,
        critical_error=has_critical,
        human_approved=False,
    )
    review.compute_overall_score()
    return review
