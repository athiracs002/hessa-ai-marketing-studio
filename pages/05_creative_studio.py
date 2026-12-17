"""UI-05: AI Creative Studio — Production & Visual Direction Workspace (MOD-06)."""

from __future__ import annotations

import html
import streamlit as st

from components.navigation import render_format_badge
from core.session_manager import (
    get_active_campaign,
    get_brand_profile,
    get_product_by_id,
)
from services.ai_client import AIClientError
from services.creative_service import enrich_creative_brief

st.markdown('<div class="hf-kicker">PRODUCTION & VISUAL DIRECTION</div>', unsafe_allow_html=True)
st.title("AI Creative Studio")
st.caption("Actionable Reel scripts, scene-by-scene breakdowns, Carousel slides, Story frames, and photography direction.")

campaign = get_active_campaign()
if not campaign or not campaign.content_items:
    st.info("No active campaign found. Generate one in Campaign Studio or load the demo campaign on Overview.")
    st.stop()

product = get_product_by_id(campaign.product_id)
brand = get_brand_profile()

item_labels = [
    f"Day {item.day_number} · {item.content_format} — {item.content_title}"
    for item in campaign.content_items
]
selected_idx = st.selectbox("Select Deliverable", range(len(item_labels)), format_func=lambda i: item_labels[i])
item = campaign.content_items[selected_idx]

photo_block = (
    f'<div class="hf-section-label">Photography Direction</div>'
    f'<p style="margin:4px 0 0 0; color:#626B65;">{html.escape(item.photography_direction)}</p>'
    if item.photography_direction
    else ""
)

st.markdown(
    f"""
    <div class="hf-panel">
        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
            <div class="hf-panel-title">Day {item.day_number} — {html.escape(item.content_title)}</div>
            {render_format_badge(item.content_format)}
        </div>
        <div class="hf-section-label">Overall Visual Direction</div>
        <p style="margin:4px 0 8px 0; color:#142D26;">{html.escape(item.visual_direction)}</p>
        {photo_block}
    </div>
    """,
    unsafe_allow_html=True,
)

if item.reel_script:
    rs = item.reel_script
    overlays_html = (
        "".join(f'<span class="hf-meta-chip">{html.escape(o)}</span>' for o in rs.text_overlays)
        if rs.text_overlays
        else '<span class="hf-supporting">None</span>'
    )
    st.markdown(
        f"""
        <div class="hf-panel">
            <div class="hf-panel-header">
                <div class="hf-panel-title">Reel Script: {html.escape(rs.reel_title)}</div>
                <span class="hf-meta-chip"><strong>Duration</strong> {rs.duration_seconds}s</span>
            </div>
            <div class="hf-chip-row" style="margin-top:0; margin-bottom:12px;">
                <span class="hf-meta-chip"><strong>Objective</strong> {html.escape(rs.objective)}</span>
                <span class="hf-meta-chip"><strong>Audio</strong> {html.escape(rs.audio_direction)}</span>
                <span class="hf-meta-chip"><strong>Camera</strong> {html.escape(rs.camera_direction)}</span>
            </div>
            <div class="hf-section-label">Opening Hook</div>
            <p style="margin:4px 0 12px 0;">{html.escape(rs.hook)}</p>
            <div class="hf-section-label">Text Overlays</div>
            <div class="hf-chip-row" style="margin-top:4px;">{overlays_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if rs.scenes:
        st.subheader("Scene-by-Scene Storyboard")
        scene_cols = st.columns(min(len(rs.scenes), 3), gap="medium")
        for idx, scene in enumerate(rs.scenes):
            with scene_cols[idx % len(scene_cols)]:
                overlay_chip = (
                    f'<div class="hf-chip-row"><span class="hf-meta-chip"><strong>Overlay</strong> {html.escape(scene.text_overlay)}</span></div>'
                    if scene.text_overlay
                    else ""
                )
                st.markdown(
                    f"""
                    <div class="hf-card" style="padding:16px 18px;">
                        <div class="hf-kicker">SCENE {scene.scene_number} · {scene.duration_seconds}S</div>
                        <p style="margin:6px 0 8px 0; font-size:13.5px;">{html.escape(scene.visual)}</p>
                        <div style="font-size:12px; color:#626B65;">Camera: {html.escape(scene.camera_direction)}</div>
                        {overlay_chip}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

if item.carousel_slides:
    st.subheader("Carousel Slide Concepts")
    slide_cols = st.columns(min(len(item.carousel_slides), 2), gap="medium")
    for idx, slide in enumerate(item.carousel_slides):
        with slide_cols[idx % len(slide_cols)]:
            overlay = (
                f'<div class="hf-chip-row"><span class="hf-meta-chip"><strong>Overlay</strong> {html.escape(slide.text_overlay)}</span></div>'
                if slide.text_overlay
                else ""
            )
            st.markdown(
                f"""
                <div class="hf-card" style="padding:16px 18px;">
                    <div class="hf-kicker">SLIDE {slide.slide_number}</div>
                    <h3 style="margin:4px 0 6px 0;">{html.escape(slide.headline)}</h3>
                    <p style="margin:0; font-size:13.5px; color:#626B65;">{html.escape(slide.visual_direction)}</p>
                    {overlay}
                </div>
                """,
                unsafe_allow_html=True,
            )

if item.story_frames:
    st.subheader("Instagram Story Sequence")
    for idx, frame in enumerate(item.story_frames, start=1):
        st.markdown(
            f'<div class="hf-card" style="padding:14px 18px;"><div class="hf-kicker">FRAME {idx}</div><p style="margin:4px 0 0 0;">{html.escape(frame)}</p></div>',
            unsafe_allow_html=True,
        )

st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
designer_notes = st.text_input(
    "Creative Designer Notes (optional)",
    placeholder="e.g., Focus on natural morning sunlight in travertine interior; 15-second vertical 9:16 Reel.",
)
if st.button("Generate / Enhance Creative Brief with AI", type="primary"):
    if product is None:
        st.error("Associated product not found.")
    else:
        try:
            with st.spinner("Crafting detailed visual and production brief..."):
                enrich_creative_brief(
                    brand=brand,
                    product=product,
                    item=item,
                    designer_notes=designer_notes,
                )
            st.success("Creative brief updated.")
            st.rerun()
        except AIClientError as err:
            st.error(f"{err.code}: {err.message}")
