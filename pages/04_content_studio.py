"""UI-04: AI Content Studio — Bilingual Editorial Workspace (MOD-05)."""

from __future__ import annotations

import html
import streamlit as st

from components.content_editor import render_content_editor
from components.navigation import render_format_badge, render_status_badge
from core.constants import CAPTION_LENGTH_OPTIONS
from core.session_manager import (
    get_active_campaign,
    get_brand_profile,
    get_product_by_id,
)
from services.ai_client import AIClientError
from services.content_service import (
    generate_caption_variations,
    regenerate_single_content_item,
)

st.markdown('<div class="hf-kicker">BILINGUAL COPYWRITING</div>', unsafe_allow_html=True)
st.title("AI Content Studio")
st.caption("Edit, copy, generate length variations, or regenerate individual items while preserving campaign context.")

campaign = get_active_campaign()
if not campaign or not campaign.content_items:
    st.info("No active campaign found. Generate one in Campaign Studio or load the demo campaign on Overview.")
    st.stop()

product = get_product_by_id(campaign.product_id)
brand = get_brand_profile()

item_labels = [
    f"Day {item.day_number} · {item.content_format} — {item.content_title} [{item.review_status.upper()}]"
    for item in campaign.content_items
]
selected_idx = st.selectbox("Select Content Item", range(len(item_labels)), format_func=lambda i: item_labels[i])
selected_item = campaign.content_items[selected_idx]

st.markdown(
    f"""
    <div class="hf-panel" style="padding:14px 20px; display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
        <div>
            <span class="hf-meta-chip"><strong>Campaign</strong> {html.escape(campaign.campaign_name)}</span>
            <span class="hf-meta-chip"><strong>Language</strong> {html.escape(campaign.language)}</span>
            <span class="hf-meta-chip"><strong>Objective</strong> {html.escape(selected_item.objective)}</span>
        </div>
        <div style="display:flex; gap:8px; align-items:center;">
            {render_format_badge(selected_item.content_format)}
            {render_status_badge(selected_item.review_status)}
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

render_content_editor(selected_item, key_prefix="content_studio")

st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
col_var, col_regen = st.columns(2, gap="large")

with col_var:
    st.markdown('<div class="hf-panel" style="padding:16px 20px; margin-bottom:10px;"><div class="hf-panel-title">Alternative Caption Variations</div><div class="hf-supporting">Generate short, standard, or long-form options grounded in verified product facts.</div></div>', unsafe_allow_html=True)
    length_style = st.selectbox("Caption Length Style (FR-046, FR-047)", CAPTION_LENGTH_OPTIONS, index=1)
    if st.button("Generate 3 Caption Variations", use_container_width=True):
        if product is None:
            st.error("Associated product not found in Product Library.")
        else:
            try:
                with st.spinner("Generating tailored caption variations..."):
                    variations = generate_caption_variations(
                        brand=brand,
                        product=product,
                        item=selected_item,
                        length_style=length_style,
                        language_mode=campaign.language,
                    )
                selected_item.alternative_captions = variations.english_variations
                for idx, v_en in enumerate(variations.english_variations, start=1):
                    st.markdown(f'<div class="hf-card" style="padding:14px 16px;"><strong>Option {idx} (EN)</strong><p style="margin:6px 0 0 0;">{html.escape(v_en)}</p></div>', unsafe_allow_html=True)
                for idx, v_ar in enumerate(variations.arabic_variations, start=1):
                    st.markdown(
                        f'<div class="rtl-arabic"><strong>خيار {idx}:</strong> {html.escape(v_ar)}</div>',
                        unsafe_allow_html=True,
                    )
            except AIClientError as err:
                st.error(f"{err.code}: {err.message}")

with col_regen:
    st.markdown('<div class="hf-panel" style="padding:16px 20px; margin-bottom:10px;"><div class="hf-panel-title">Regenerate Selected Item Only</div><div class="hf-supporting">Revise this deliverable while preserving every other campaign day.</div></div>', unsafe_allow_html=True)
    revision_notes = st.text_area(
        "Revision Instructions",
        placeholder="e.g., Make the opening hook more poetic and emphasize Dubai Design District fitting.",
        height=90,
    )
    if st.button("Regenerate This Item", type="primary", use_container_width=True):
        if product is None:
            st.error("Associated product not found in Product Library.")
        else:
            try:
                with st.spinner("Regenerating selected item while preserving other calendar days..."):
                    regenerate_single_content_item(
                        brand=brand,
                        product=product,
                        campaign=campaign,
                        content_id=selected_item.content_id,
                        revision_instructions=revision_notes,
                    )
                st.success(f"Day {selected_item.day_number} regenerated successfully.")
                st.rerun()
            except AIClientError as err:
                st.error(f"{err.code}: {err.message}")
