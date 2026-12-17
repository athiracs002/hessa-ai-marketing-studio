"""Streamlit session state lifecycle and active workspace store."""

from __future__ import annotations

from datetime import date
from typing import Dict, List, Optional

import streamlit as st

from core.config import get_config
from models.brand import BrandProfile
from models.campaign import Campaign
from models.product import Product
from models.quality_review import QualityReview
from utils.file_handler import load_brand_profile, load_products, load_sample_campaign


def init_session_state() -> None:
    """Initialize required session keys once per browser session."""
    config = get_config()

    if "brand_profile" not in st.session_state:
        st.session_state["brand_profile"] = load_brand_profile(config.brand_profile_path)

    if "products" not in st.session_state:
        st.session_state["products"] = load_products(config.products_path)

    if "selected_product_id" not in st.session_state:
        products: List[Product] = st.session_state["products"]
        active = [p for p in products if p.status == "Active"]
        first = active[0] if active else (products[0] if products else None)
        st.session_state["selected_product_id"] = first.product_id if first else None

    if "campaigns" not in st.session_state:
        st.session_state["campaigns"] = []

    if "active_campaign_id" not in st.session_state:
        st.session_state["active_campaign_id"] = None

    if "quality_reviews" not in st.session_state:
        st.session_state["quality_reviews"] = {}

    if "manual_corrections_count" not in st.session_state:
        st.session_state["manual_corrections_count"] = 0

    if "campaign_start_date" not in st.session_state:
        st.session_state["campaign_start_date"] = date.today()

    if "productivity_inputs" not in st.session_state:
        st.session_state["productivity_inputs"] = {
            "manual_prep_minutes": 120.0,
            "human_review_minutes": 20.0,
            "campaigns_per_month": 4,
        }


def get_brand_profile() -> BrandProfile:
    """Return active session BrandProfile."""
    init_session_state()
    return st.session_state["brand_profile"]


def set_brand_profile(profile: BrandProfile) -> None:
    """Update active session BrandProfile."""
    st.session_state["brand_profile"] = profile


def get_products() -> List[Product]:
    """Return active session Product list."""
    init_session_state()
    return st.session_state["products"]


def get_active_products() -> List[Product]:
    """Return only Active (non-archived) products for campaign selection."""
    return [p for p in get_products() if p.status == "Active"]


def get_product_by_id(product_id: Optional[str]) -> Optional[Product]:
    """Look up a product by ID from session state."""
    if not product_id:
        return None
    for product in get_products():
        if product.product_id == product_id:
            return product
    return None


def upsert_product(product: Product) -> None:
    """Add or update a product in session state."""
    products = get_products()
    for idx, existing in enumerate(products):
        if existing.product_id == product.product_id:
            products[idx] = product
            return
    products.append(product)


def get_campaigns() -> List[Campaign]:
    """Return all campaigns generated or loaded in the session."""
    init_session_state()
    return st.session_state["campaigns"]


def add_campaign(campaign: Campaign, make_active: bool = True) -> None:
    """Store a campaign in session history and optionally make it active."""
    campaigns = get_campaigns()
    for idx, existing in enumerate(campaigns):
        if existing.campaign_id == campaign.campaign_id:
            campaigns[idx] = campaign
            if make_active:
                st.session_state["active_campaign_id"] = campaign.campaign_id
            return
    campaigns.insert(0, campaign)
    if make_active:
        st.session_state["active_campaign_id"] = campaign.campaign_id


def get_active_campaign() -> Optional[Campaign]:
    """Return currently selected campaign or most recent campaign."""
    campaigns = get_campaigns()
    if not campaigns:
        return None
    active_id = st.session_state.get("active_campaign_id")
    if active_id:
        for camp in campaigns:
            if camp.campaign_id == active_id:
                return camp
    st.session_state["active_campaign_id"] = campaigns[0].campaign_id
    return campaigns[0]


def load_demo_campaign_into_session() -> Campaign:
    """Load the clearly labeled cached offline demonstration campaign."""
    config = get_config()
    demo = load_sample_campaign(config.sample_campaign_path)
    add_campaign(demo, make_active=True)
    return demo


def get_quality_reviews() -> Dict[str, QualityReview]:
    """Return mapping of content_id -> QualityReview."""
    init_session_state()
    return st.session_state["quality_reviews"]


def increment_manual_corrections(delta: int = 1) -> None:
    """Track human edits for productivity evaluation (FR-096)."""
    init_session_state()
    st.session_state["manual_corrections_count"] += max(0, delta)
