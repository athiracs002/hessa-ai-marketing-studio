"""Reusable Campaign summary card component (UI-01)."""

from __future__ import annotations

import html
import streamlit as st

from components.navigation import render_status_badge
from models.campaign import Campaign


def render_campaign_card(campaign: Campaign) -> bool:
    """Render a campaign overview card; returns True if user clicks Set Active Campaign."""
    demo_tag = " · SAMPLE DEMO" if campaign.is_sample_demo else ""
    badge = render_status_badge(campaign.status)
    st.markdown(
        f"""
        <div class="hf-card">
            <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:0.75rem; flex-wrap:wrap;">
                <div>
                    <div class="hf-kicker">{campaign.duration}-DAY {html.escape(campaign.objective.upper())}{demo_tag}</div>
                    <h3 style="margin: 0.2rem 0 0.35rem 0;">{html.escape(campaign.campaign_name)}</h3>
                    <div class="hf-chip-row" style="margin-top:0.35rem;">
                        <span class="hf-meta-chip"><strong>Product</strong> {html.escape(campaign.product_name)}</span>
                        <span class="hf-meta-chip"><strong>Language</strong> {html.escape(campaign.language)}</span>
                        <span class="hf-meta-chip"><strong>AI Time</strong> {campaign.generation_time:.2f}s</span>
                        <span class="hf-meta-chip"><strong>Items</strong> {len(campaign.content_items)}</span>
                    </div>
                </div>
                <div>{badge}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    return st.button("Set Active Campaign", key=f"activate_{campaign.campaign_id}")
