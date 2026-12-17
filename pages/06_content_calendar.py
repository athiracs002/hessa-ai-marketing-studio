"""UI-06: Content Calendar & Export Manager (MOD-07, MOD-09)."""

from __future__ import annotations

from datetime import date
import html
import pandas as pd
import streamlit as st

from components.content_editor import render_content_editor
from components.navigation import render_format_badge, render_status_badge
from core.session_manager import (
    get_active_campaign,
    get_brand_profile,
    get_product_by_id,
    get_quality_reviews,
)
from services.ai_client import AIClientError
from services.calendar_service import (
    apply_start_date,
    get_ordered_items,
    update_item_publishing_date,
    update_item_review_status,
)
from services.content_service import regenerate_single_content_item
from services.export_service import (
    export_campaign_csv_bytes,
    export_campaign_json_bytes,
    export_single_item_json_bytes,
)

st.markdown('<div class="hf-kicker">PUBLISHING SCHEDULE & EXPORT</div>', unsafe_allow_html=True)
st.title("Content Calendar")
st.caption("Organize chronological publishing dates, update statuses, and export UTF-8 CSV or JSON deliverables. No automatic publishing is performed.")

campaign = get_active_campaign()
if not campaign or not campaign.content_items:
    st.info("No active campaign found. Generate one in Campaign Studio or load the demo campaign on Overview.")
    st.stop()

product = get_product_by_id(campaign.product_id)
brand = get_brand_profile()
reviews = get_quality_reviews()

col_date, col_view, col_csv, col_json = st.columns([1.4, 1.2, 1.2, 1.2])
with col_date:
    start_date = st.date_input(
        "Campaign Start Date (FR-072)",
        value=st.session_state.get("campaign_start_date", date.today()),
    )
    if st.button("Apply Start Date", use_container_width=True):
        st.session_state["campaign_start_date"] = start_date
        apply_start_date(campaign, start_date)
        st.success(f"Assigned chronological dates starting {start_date.isoformat()}.")
with col_view:
    view_mode = st.radio("Display Mode (FR-066)", ["Card View", "Table View"], horizontal=True)
with col_csv:
    csv_bytes = export_campaign_csv_bytes(campaign, product=product)
    st.download_button(
        label="Export Calendar CSV",
        data=csv_bytes,
        file_name=f"{campaign.product_id}_campaign_calendar.csv",
        mime="text/csv",
        type="primary",
        use_container_width=True,
    )
with col_json:
    json_bytes = export_campaign_json_bytes(campaign, product=product)
    st.download_button(
        label="Export Strategy JSON",
        data=json_bytes,
        file_name=f"{campaign.product_id}_campaign.json",
        mime="application/json",
        use_container_width=True,
    )

st.markdown(
    """
    <div class="hf-chip-row" style="margin-bottom:16px;">
        <span class="hf-fmt-badge hf-fmt-reel">Reel</span>
        <span class="hf-fmt-badge hf-fmt-post">Post</span>
        <span class="hf-fmt-badge hf-fmt-carousel">Carousel</span>
        <span class="hf-fmt-badge hf-fmt-story">Story</span>
    </div>
    """,
    unsafe_allow_html=True,
)

ordered_items = get_ordered_items(campaign)

if view_mode == "Table View":
    rows = [
        {
            "Day": item.day_number,
            "Date": item.publishing_date.isoformat() if item.publishing_date else "Unscheduled",
            "Format": item.content_format,
            "Title": item.content_title,
            "Objective": item.objective,
            "CTA": item.call_to_action,
            "Status": item.review_status.upper(),
        }
        for item in ordered_items
    ]
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
else:
    for item in ordered_items:
        review = reviews.get(item.content_id)
        badge_html = render_status_badge(
            item.review_status,
            critical_error=bool(review and review.critical_error),
        )
        fmt_badge = render_format_badge(item.content_format)
        date_str = item.publishing_date.isoformat() if item.publishing_date else "Unscheduled"

        st.markdown(
            f"""
            <div class="hf-card">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:12px; flex-wrap:wrap;">
                    <div>
                        <div style="display:flex; align-items:center; gap:8px; margin-bottom:4px;">
                            <span class="hf-kicker" style="margin-bottom:0;">DAY {item.day_number}</span>
                            {fmt_badge}
                        </div>
                        <h3 style="margin:4px 0 6px 0;">{html.escape(item.content_title)}</h3>
                        <div class="hf-chip-row" style="margin-top:4px;">
                            <span class="hf-meta-chip"><strong>Date</strong> {date_str}</span>
                            <span class="hf-meta-chip"><strong>Objective</strong> {html.escape(item.objective)}</span>
                            <span class="hf-meta-chip"><strong>CTA</strong> {html.escape(item.call_to_action)}</span>
                        </div>
                    </div>
                    <div>{badge_html}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander(f"Manage Day {item.day_number} — Edit, Reschedule, Regenerate, or Export"):
            render_content_editor(item, key_prefix="calendar")

            c_d, c_s, c_e = st.columns(3)
            with c_d:
                new_pub_date = st.date_input(
                    "Publishing Date",
                    value=item.publishing_date or date.today(),
                    key=f"cal_date_{item.content_id}",
                )
                if st.button("Update Date", key=f"cal_date_btn_{item.content_id}"):
                    update_item_publishing_date(campaign, item.content_id, new_pub_date)
                    st.success("Date updated.")
                    st.rerun()

            with c_s:
                target_status = st.selectbox(
                    "Review Status",
                    ["draft", "reviewed", "approved"],
                    index=["draft", "reviewed", "approved"].index(item.review_status),
                    key=f"cal_stat_{item.content_id}",
                )
                confirm_human = st.checkbox(
                    "Confirm human review approval",
                    key=f"cal_confirm_{item.content_id}",
                )
                if st.button("Update Status", key=f"cal_stat_btn_{item.content_id}"):
                    ok, msg = update_item_review_status(
                        campaign=campaign,
                        content_id=item.content_id,
                        new_status=target_status,
                        review=review,
                        human_confirmed=confirm_human,
                    )
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

            with c_e:
                single_json = export_single_item_json_bytes(campaign, item, product=product)
                st.download_button(
                    "Export Item JSON",
                    data=single_json,
                    file_name=f"{campaign.product_id}_day_{item.day_number}.json",
                    mime="application/json",
                    key=f"cal_exp_{item.content_id}",
                    use_container_width=True,
                )
                regen_note = st.text_input(
                    "Quick Revision Note",
                    key=f"cal_regen_note_{item.content_id}",
                    placeholder="Optional instruction",
                )
                if st.button("Regenerate Day", key=f"cal_regen_btn_{item.content_id}"):
                    if product is None:
                        st.error("Product not found.")
                    else:
                        try:
                            with st.spinner(f"Regenerating Day {item.day_number}..."):
                                regenerate_single_content_item(
                                    brand=brand,
                                    product=product,
                                    campaign=campaign,
                                    content_id=item.content_id,
                                    revision_instructions=regen_note,
                                )
                            st.success(f"Day {item.day_number} regenerated.")
                            st.rerun()
                        except AIClientError as err:
                            st.error(f"{err.code}: {err.message}")
