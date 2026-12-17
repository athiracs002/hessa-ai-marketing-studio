"""Persistent CRUD, filtering, sorting, and campaign-reference checks for Products."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import re
from typing import List, Optional, Tuple

from core.config import get_config
from models.campaign import Campaign
from models.product import Product
from services.image_service import cleanup_unreferenced_images
from utils.file_handler import save_products

_PID_RE = re.compile(r"^HF(\d+)$", re.IGNORECASE)


def generate_next_product_id(products: List[Product]) -> str:
    """Auto-generate the next sequential HFxxx product ID without collisions."""
    existing_ids = {p.product_id.upper() for p in products}
    max_num = 0
    for pid in existing_ids:
        match = _PID_RE.match(pid)
        if match:
            max_num = max(max_num, int(match.group(1)))
    candidate_num = max_num + 1
    while f"HF{candidate_num:03d}" in existing_ids:
        candidate_num += 1
    return f"HF{candidate_num:03d}"


def get_campaign_references(product_id: str, campaigns: List[Campaign]) -> List[Campaign]:
    """Return existing campaigns referencing `product_id`."""
    return [camp for camp in campaigns if camp.product_id == product_id]


def create_product(
    products: List[Product],
    product: Product,
    products_path: Optional[Path] = None,
) -> Product:
    """Validate uniqueness, timestamp, persist, and append a new Product."""
    if any(p.product_id.lower() == product.product_id.lower() for p in products):
        raise ValueError(f"Product ID '{product.product_id}' already exists.")

    now = datetime.now(timezone.utc)
    product.created_date = now
    product.updated_date = now
    products.append(product)
    save_products(products_path or get_config().products_path, products)
    return product


def update_product(
    products: List[Product],
    updated_product: Product,
    products_path: Optional[Path] = None,
    images_dir: Optional[Path] = None,
) -> Product:
    """Update an existing Product, persist JSON, and remove orphaned local images."""
    target_idx: Optional[int] = None
    previous_images: List[str] = []
    for idx, existing in enumerate(products):
        if existing.product_id == updated_product.product_id:
            target_idx = idx
            previous_images = existing.all_images
            updated_product.created_date = existing.created_date
            break

    if target_idx is None:
        raise ValueError(f"Product '{updated_product.product_id}' not found.")

    updated_product.updated_date = datetime.now(timezone.utc)
    products[target_idx] = updated_product
    save_products(products_path or get_config().products_path, products)

    removed_refs = [ref for ref in previous_images if ref not in updated_product.all_images]
    if removed_refs:
        cleanup_unreferenced_images(products, removed_refs, images_dir=images_dir)

    return updated_product


def set_product_status(
    products: List[Product],
    product_id: str,
    status: str,
    products_path: Optional[Path] = None,
) -> Product:
    """Transition a product between 'Active' and 'Archived' and persist."""
    if status not in {"Active", "Archived"}:
        raise ValueError("Status must be 'Active' or 'Archived'.")
    for idx, existing in enumerate(products):
        if existing.product_id == product_id:
            updated = existing.model_copy(
                update={
                    "status": status,
                    "updated_date": datetime.now(timezone.utc),
                }
            )
            products[idx] = updated
            save_products(products_path or get_config().products_path, products)
            return updated
    raise ValueError(f"Product '{product_id}' not found.")


def delete_product(
    products: List[Product],
    product_id: str,
    products_path: Optional[Path] = None,
    images_dir: Optional[Path] = None,
) -> Tuple[bool, str]:
    """Delete a product from the catalog and clean up unreferenced local images.

    Does not delete or mutate existing campaigns.
    """
    target_idx: Optional[int] = None
    removed_images: List[str] = []
    product_name = product_id
    for idx, existing in enumerate(products):
        if existing.product_id == product_id:
            target_idx = idx
            removed_images = existing.all_images
            product_name = existing.product_name
            break

    if target_idx is None:
        return False, f"Product '{product_id}' not found."

    products.pop(target_idx)
    save_products(products_path or get_config().products_path, products)
    if removed_images:
        cleanup_unreferenced_images(products, removed_images, images_dir=images_dir)

    return True, f"Deleted product '{product_name}' ({product_id})."


def filter_and_sort_products(
    products: List[Product],
    query: str = "",
    category: str = "All",
    collection: str = "All",
    status_filter: str = "Active",
    sort_by: str = "Product ID (A–Z)",
) -> List[Product]:
    """Filter products by search, category, collection, status and sort order."""
    q = query.strip().lower()
    filtered = [
        p
        for p in products
        if (status_filter == "All" or p.status == status_filter)
        and (category == "All" or p.category == category)
        and (collection == "All" or (p.collection or "") == collection)
        and (
            not q
            or q in p.product_name.lower()
            or q in p.product_id.lower()
            or q in p.category.lower()
            or (p.collection and q in p.collection.lower())
            or (p.colour and q in p.colour.lower())
            or (p.material and q in p.material.lower())
        )
    ]

    if sort_by == "Recently Updated":
        return sorted(filtered, key=lambda p: p.updated_date, reverse=True)
    if sort_by == "Name (A–Z)":
        return sorted(filtered, key=lambda p: p.product_name.lower())
    if sort_by == "Price (Low–High)":
        return sorted(filtered, key=lambda p: (p.price is None, p.price or 0.0))
    if sort_by == "Price (High–Low)":
        return sorted(filtered, key=lambda p: (p.price is None, -(p.price or 0.0)))
    return sorted(filtered, key=lambda p: p.product_id.lower())
