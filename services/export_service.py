"""Export manager for UTF-8 CSV (formula-safe) and JSON deliverables (MOD-09)."""

from __future__ import annotations

import csv
import io
import json
from typing import List

from models.campaign import Campaign
from models.content import ContentItem
from models.product import Product
from utils.text_utils import sanitize_csv_cell


CSV_COLUMNS = [
    "campaign_id",
    "campaign_name",
    "day_number",
    "publishing_date",
    "content_format",
    "content_title",
    "objective",
    "caption_english",
    "caption_arabic",
    "hashtags",
    "call_to_action",
    "visual_direction",
    "review_status",
    "is_draft_material",
    "product_id",
    "product_name",
    "product_url",
    "product_verification_date",
]


def _item_to_row(
    campaign: Campaign,
    item: ContentItem,
    product: Product | None,
) -> List[str]:
    """Convert a ContentItem into a formula-neutralized CSV row."""
    pub_date = item.publishing_date.isoformat() if item.publishing_date else ""
    product_name = product.product_name if product else campaign.product_name
    product_url = (product.product_url or "") if product else campaign.product_url
    verification_date = (
        product.verification_date.isoformat() if product else ""
    )
    is_draft = "YES (DRAFT)" if item.review_status != "approved" else "NO (APPROVED)"

    raw_values = [
        campaign.campaign_id,
        campaign.campaign_name,
        item.day_number,
        pub_date,
        item.content_format,
        item.content_title,
        item.objective,
        item.caption_english or "",
        item.caption_arabic or "",
        " ".join(item.hashtags),
        item.call_to_action,
        item.visual_direction,
        item.review_status.upper(),
        is_draft,
        campaign.product_id,
        product_name,
        product_url,
        verification_date,
    ]
    return [sanitize_csv_cell(val) for val in raw_values]


def export_campaign_csv_bytes(
    campaign: Campaign,
    product: Product | None = None,
) -> bytes:
    """Serialize campaign calendar to UTF-8 BOM CSV bytes preserving Arabic text (FR-085, FR-086)."""
    buffer = io.StringIO()
    writer = csv.writer(buffer, quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n")
    writer.writerow(CSV_COLUMNS)
    ordered_items = sorted(campaign.content_items, key=lambda x: x.day_number)
    for item in ordered_items:
        writer.writerow(_item_to_row(campaign, item, product))
    # UTF-8 with BOM ensures Arabic characters open cleanly in Microsoft Excel
    return buffer.getvalue().encode("utf-8-sig")


def export_campaign_json_bytes(
    campaign: Campaign,
    product: Product | None = None,
) -> bytes:
    """Serialize full campaign strategy, calendar, and product attribution to JSON (FR-087)."""
    payload = {
        "campaign": campaign.model_dump(mode="json"),
        "product_source": product.model_dump(mode="json") if product else {
            "product_id": campaign.product_id,
            "product_name": campaign.product_name,
            "product_url": campaign.product_url,
        },
        "draft_notice": (
            "Contains unapproved draft items."
            if any(item.review_status != "approved" for item in campaign.content_items)
            else "All items approved by human review."
        ),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def export_single_item_json_bytes(
    campaign: Campaign,
    item: ContentItem,
    product: Product | None = None,
) -> bytes:
    """Serialize an individual content item with attribution (FR-088)."""
    payload = {
        "campaign_id": campaign.campaign_id,
        "campaign_name": campaign.campaign_name,
        "product_id": campaign.product_id,
        "product_url": (product.product_url or "") if product else campaign.product_url,
        "content_item": item.model_dump(mode="json"),
    }
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
