"""UI-07: Brand Quality Checker & Human Approval Gate (MOD-08)."""

from __future__ import annotations

import html
import streamlit as st

from components.content_editor import render_content_editor
from components.navigation import render_format_badge, render_status_badge
from components.quality_indicator import render_quality_indicator
from core.session_manager import (
    get_active_campaign,
    get_brand_profile,
    get_product_by_id,
    get_quality_reviews,
)
from services.ai_client import GeminiAIClient
from services.calendar_service import update_item_review_status
from services.validation_service import evaluate_content_item

st.markdown('<div class="hf-kicker">FACTUAL & BRAND COMPLIANCE</div>', unsafe_allow_html=True)
st.title("Brand Review")
st.caption("Validate product prices, prohibited claims, bilingual consistency, and weighted Q scores before human approval.")

campaign = get_active_campaign()
if not campaign or not campaign.content_items:
    st.info("No active campaign found. Generate one in Campaign Studio or load the demo campaign on Overview.")
    st.stop()

product = get_product_by_id(campaign.product_id)
if product is None:
    st.error("Verified product record is missing from Product Library.")
    st.stop()

brand = get_brand_profile()
reviews = get_quality_reviews()

col_mode, col_btn = st.columns([2, 1])
with col_mode:
    use_ai = st.checkbox(
        "Include AI advisory tone & bilingual evaluation (uses Gemini API when configured)",
        value=False,
    )
with col_btn:
    if st.button("Evaluate All Campaign Items", type="primary", use_container_width=True):
        client = GeminiAIClient() if use_ai else None
        with st.spinner("Running deterministic factual checks and quality scoring..."):
            for item in campaign.content_items:
                reviews[item.content_id] = evaluate_content_item(
                    item=item,
                    product=product,
                    brand=brand,
                    language_mode=campaign.language,
                    campaign=campaign,
                    ai_client=client,
                    use_ai_review=use_ai,
                )
        st.success(f"Evaluated {len(campaign.content_items)} items.")

st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

for item in sorted(campaign.content_items, key=lambda x: x.day_number):
    review = reviews.get(item.content_id)
    badge = render_status_badge(
        item.review_status,
        critical_error=bool(review and review.critical_error),
    )
    fmt_badge = render_format_badge(item.content_format)

    st.markdown(
        f"""
        <div class="hf-panel" style="padding:16px 20px; margin-bottom:10px;">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                <div style="display:flex; align-items:center; gap:10px; flex-wrap:wrap;">
                    <span class="hf-kicker" style="margin-bottom:0;">DAY {item.day_number}</span>
                    {fmt_badge}
                    <h3 style="margin:0;">{html.escape(item.content_title)}</h3>
                </div>
                <div>{badge}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if review is None:
        if st.button(f"Run Quality Check for Day {item.day_number}", key=f"eval_{item.content_id}"):
            client = GeminiAIClient() if use_ai else None
            reviews[item.content_id] = evaluate_content_item(
                item=item,
                product=product,
                brand=brand,
                language_mode=campaign.language,
                campaign=campaign,
                ai_client=client,
                use_ai_review=use_ai,
            )
            st.rerun()
    else:
        render_quality_indicator(review, item.review_status)

        with st.expander("Correct Flagged Content Manually (FR-083)"):
            render_content_editor(item, key_prefix="review")

        c_recheck, c_rev, c_app = st.columns([1.1, 1.1, 1.8])
        with c_recheck:
            if st.button("Re-run Check", key=f"recheck_{item.content_id}", use_container_width=True):
                client = GeminiAIClient() if use_ai else None
                reviews[item.content_id] = evaluate_content_item(
                    item=item,
                    product=product,
                    brand=brand,
                    language_mode=campaign.language,
                    campaign=campaign,
                    ai_client=client,
                    use_ai_review=use_ai,
                )
                st.rerun()
        with c_rev:
            if st.button("Mark Under Review", key=f"mark_rev_{item.content_id}", use_container_width=True):
                ok, msg = update_item_review_status(campaign, item.content_id, "reviewed", review=review)
                if ok:
                    st.rerun()
                else:
                    st.error(msg)
        with c_app:
            human_ok = st.checkbox(
                "I confirm factual & bilingual human approval",
                key=f"human_ok_{item.content_id}",
                disabled=review.critical_error,
            )
            if st.button(
                "Approve Content",
                key=f"approve_{item.content_id}",
                type="primary",
                disabled=review.critical_error,
                use_container_width=True,
            ):
                ok, msg = update_item_review_status(
                    campaign=campaign,
                    content_id=item.content_id,
                    new_status="approved",
                    review=review,
                    human_confirmed=human_ok,
                )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
