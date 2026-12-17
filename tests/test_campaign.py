"""Functional and schema tests for campaign generation and AI error handling (TC-001–TC-015)."""

from __future__ import annotations

from datetime import date
from types import SimpleNamespace
from typing import List

import pytest

from core.config import AppConfig, DATA_DIR
from models.campaign import CampaignConfig
from models.product import Product
from services.ai_client import AIClientError, GeminiAIClient
from services.campaign_service import generate_campaign
from utils.file_handler import load_brand_profile, load_products, load_sample_campaign


def _make_mock_sdk(responses: List[object]) -> object:
    """Create a fake google-genai SDK client returning sequential responses or raising exceptions."""
    iterator = iter(responses)

    class _FakeModels:
        def generate_content(self, **kwargs):
            nxt = next(iterator)
            if isinstance(nxt, Exception):
                raise nxt
            return SimpleNamespace(text=nxt)

    return SimpleNamespace(models=_FakeModels())


def _sample_json_campaign(days: int, bilingual: bool = True) -> str:
    import json

    items = []
    for d in range(1, days + 1):
        items.append(
            {
                "day": d,
                "format": "Reel" if d == 1 else "Post",
                "title": f"Editorial Look Day {d}",
                "objective": "Product discovery",
                "caption_english": f"Refined modest elegance on Day {d} at 1800 AED.",
                "caption_arabic": f"أناقة عصرية في اليوم {d} بسعر 1800 درهم إماراتي." if bilingual else None,
                "hashtags": ["#HessaFalasi", "#ModestLuxury"],
                "visual_direction": "Minimalist sunlit travertine backdrop.",
                "cta": "Discover at hessafalasi.com",
                "reel_script": {
                    "reel_title": "Architectural Collar",
                    "objective": "Product discovery",
                    "duration_seconds": 15,
                    "hook": "Close-up of collar line",
                    "scenes": [
                        {
                            "scene_number": 1,
                            "duration_seconds": 5,
                            "visual": "Collar glide",
                            "camera_direction": "Macro pan",
                            "text_overlay": "Hessa Falasi",
                        }
                    ],
                    "camera_direction": "Smooth 24fps gimbal",
                    "text_overlays": ["Hessa Falasi"],
                    "audio_direction": "Minimal piano",
                }
                if d == 1
                else None,
            }
        )
    return json.dumps(
        {
            "campaign_name": "Timeless Grace",
            "strategy": "Editorial storytelling grounded in verified attributes.",
            "key_messages": ["Minimalist tailoring", "Dubai Design District heritage"],
            "recommended_formats": ["Reel", "Post"],
            "cta_strategy": "Invite online discovery and d3 boutique visits.",
            "recommended_kpis": ["Product page visits", "Content saves"],
            "content_calendar": items,
        },
        ensure_ascii=False,
    )


def test_tc001_load_valid_product_dataset() -> None:
    products = load_products(DATA_DIR / "products.json")
    assert len(products) >= 10
    assert all(p.product_id and p.product_url for p in products)


def test_product_requires_currency_when_price_set() -> None:
    with pytest.raises(ValueError, match="Currency is required"):
        Product(
            product_id="HF999",
            product_name="Test Abaya",
            category="Abayas",
            description="Test description",
            price=1800.0,
            currency=None,
            product_url="https://www.hessafalasi.com/test",
            verification_date=date(2026, 12, 17),
        )


def test_tc003_tc004_tc005_generate_seven_and_three_day_campaigns() -> None:
    brand = load_brand_profile(DATA_DIR / "brand_profile.json")
    product = load_products(DATA_DIR / "products.json")[0]

    for duration in (7, 3):
        sdk = _make_mock_sdk([_sample_json_campaign(duration, bilingual=True)])
        client = GeminiAIClient(sdk_client=sdk)
        cfg = CampaignConfig(
            product_id=product.product_id,
            objective="Product discovery",
            target_audience="UAE & GCC luxury shoppers",
            duration=duration,
            language="bilingual",
            tone="Elegant",
        )
        campaign = generate_campaign(brand, product, cfg, ai_client=client)
        assert len(campaign.content_items) == duration
        assert all(item.review_status == "draft" for item in campaign.content_items)
        assert all(item.caption_english and item.caption_arabic for item in campaign.content_items)


def test_err01_no_product_selected() -> None:
    brand = load_brand_profile(DATA_DIR / "brand_profile.json")
    cfg = CampaignConfig(
        product_id="HF001",
        objective="Brand awareness",
        target_audience="UAE shoppers",
        duration=3,
        language="English",
        tone="Minimal",
    )
    with pytest.raises(AIClientError) as exc_info:
        generate_campaign(brand, None, cfg)
    assert exc_info.value.code == "ERR-01"


def test_err03_missing_api_key() -> None:
    cfg = AppConfig(
        gemini_api_key="",
        gemini_model="gemini-3.5-flash-lite",
        request_timeout_seconds=90,
        generation_temperature=0.7,
        evaluation_temperature=0.1,
        max_retries=2,
        products_path=DATA_DIR / "products.json",
        brand_profile_path=DATA_DIR / "brand_profile.json",
        sample_campaign_path=DATA_DIR / "sample_campaign.json",
    )
    client = GeminiAIClient(config=cfg)
    with pytest.raises(AIClientError) as exc_info:
        client._get_client()
    assert exc_info.value.code == "ERR-03"


def test_tc014_invalid_json_bounded_retry_then_success() -> None:
    brand = load_brand_profile(DATA_DIR / "brand_profile.json")
    product = load_products(DATA_DIR / "products.json")[0]
    sdk = _make_mock_sdk(["NOT VALID JSON", _sample_json_campaign(3)])
    client = GeminiAIClient(sdk_client=sdk)
    cfg = CampaignConfig(
        product_id=product.product_id,
        objective="Product discovery",
        target_audience="UAE shoppers",
        duration=3,
        language="bilingual",
        tone="Elegant",
    )
    campaign = generate_campaign(brand, product, cfg, ai_client=client)
    assert len(campaign.content_items) == 3


def test_tc014_invalid_json_exhausts_retries() -> None:
    sdk = _make_mock_sdk(["bad", "still bad", "still invalid"])
    client = GeminiAIClient(sdk_client=sdk)
    from models.campaign import AICampaignPayload

    with pytest.raises(AIClientError) as exc_info:
        client.generate_structured("sys", "user", AICampaignPayload)
    assert exc_info.value.code == "ERR-08"


def test_tc015_timeout_error_mapped_cleanly() -> None:
    sdk = _make_mock_sdk([TimeoutError("Request timed out")])
    client = GeminiAIClient(sdk_client=sdk)
    from models.campaign import AICampaignPayload

    with pytest.raises(AIClientError) as exc_info:
        client.generate_structured("sys", "user", AICampaignPayload)
    assert exc_info.value.code == "ERR-07"


def test_sample_demo_campaign_loads() -> None:
    demo = load_sample_campaign(DATA_DIR / "sample_campaign.json")
    assert demo.is_sample_demo is True
    assert len(demo.content_items) == demo.duration
