"""Calendar scheduling, chronological sorting, and status lifecycle service (MOD-07)."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Optional

from models.campaign import Campaign
from models.content import ContentItem
from models.quality_review import QualityReview


def apply_start_date(campaign: Campaign, start_date: date) -> Campaign:
    """Assign sequential publishing dates starting at `start_date` (FR-072)."""
    for item in campaign.content_items:
        item.publishing_date = start_date + timedelta(days=item.day_number - 1)
    return campaign


def get_ordered_items(campaign: Campaign) -> list[ContentItem]:
    """Return calendar items sorted chronologically by day_number / publishing_date (FR-065)."""
    return sorted(
        campaign.content_items,
        key=lambda item: (item.day_number, item.publishing_date or date.max),
    )


def update_item_publishing_date(
    campaign: Campaign,
    content_id: str,
    new_date: date,
) -> bool:
    """Update publishing date of a specific content item (FR-069)."""
    for item in campaign.content_items:
        if item.content_id == content_id:
            item.publishing_date = new_date
            item.updated_at = datetime.now(timezone.utc)
            return True
    return False


def update_item_review_status(
    campaign: Campaign,
    content_id: str,
    new_status: str,
    review: Optional[QualityReview] = None,
    human_confirmed: bool = False,
) -> tuple[bool, str]:
    """Update review status while enforcing BR-010 and BR-011 approval gates.

    Returns (success, message).
    """
    if new_status not in {"draft", "reviewed", "approved"}:
        return False, f"Unsupported status: {new_status}"

    target: Optional[ContentItem] = None
    for item in campaign.content_items:
        if item.content_id == content_id:
            target = item
            break

    if target is None:
        return False, "Content item not found."

    if new_status == "approved":
        if not human_confirmed:
            return False, "Human approval confirmation is required before marking content approved (BR-010)."
        if review is None:
            return False, "Run Brand Quality Checker before approving content."
        if review.critical_error:
            return False, "Approval blocked: critical factual errors must be corrected first (BR-011)."
        review.human_approved = True

    target.review_status = new_status  # type: ignore[assignment]
    target.updated_at = datetime.now(timezone.utc)
    _sync_campaign_status(campaign)
    return True, f"Item status updated to {new_status}."


def _sync_campaign_status(campaign: Campaign) -> None:
    """Derive overall campaign status from its items."""
    if not campaign.content_items:
        campaign.status = "draft"
        return
    statuses = {item.review_status for item in campaign.content_items}
    if statuses == {"approved"}:
        campaign.status = "approved"
    elif "reviewed" in statuses or "approved" in statuses:
        campaign.status = "reviewed"
    else:
        campaign.status = "draft"
