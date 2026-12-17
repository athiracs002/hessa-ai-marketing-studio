"""JSON file loading and persistence helpers for local knowledge base files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import List

from models.brand import BrandProfile
from models.campaign import Campaign
from models.product import Product, ProductCatalog


def load_brand_profile(path: Path) -> BrandProfile:
    """Load and validate BrandProfile from JSON."""
    with path.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)
    return BrandProfile.model_validate(raw)


def save_brand_profile(path: Path, profile: BrandProfile) -> None:
    """Persist validated BrandProfile to JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(profile.model_dump(mode="json"), handle, ensure_ascii=False, indent=2)


def load_products(path: Path) -> List[Product]:
    """Load and validate Product records from JSON."""
    with path.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)
    catalog = ProductCatalog.model_validate(raw)
    return catalog.products


def save_products(path: Path, products: List[Product]) -> None:
    """Persist ProductCatalog to JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    catalog = ProductCatalog(products=products)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(catalog.model_dump(mode="json"), handle, ensure_ascii=False, indent=2)


def load_sample_campaign(path: Path) -> Campaign:
    """Load the cached offline demonstration campaign."""
    with path.open("r", encoding="utf-8") as handle:
        raw = json.load(handle)
    return Campaign.model_validate(raw)
