"""UI-03: AI Campaign Studio — Split-Panel Strategy Workspace (MOD-04)."""

from __future__ import annotations

from datetime import date
import html
import streamlit as st

from components.navigation import render_format_badge, render_status_badge
from core.constants import (
    CAMPAIGN_DURATIONS,
    CAMPAIGN_LANGUAGES,
    CAMPAIGN_OBJECTIVES,
    CAMPAIGN_THEMES,
    CAMPAIGN_TONES,
    CONTENT_FORMATS,
)
from core.session_manager import (
    add_campaign,
    get_active_campaign,
    get_active_products,
    get_brand_profile,
    get_product_by_id,
    load_demo_campaign_into_session,
)
from models.campaign import CampaignConfig
from services.ai_client import AIClientError
from services.campaign_service import generate_campaign

st.markdown('<div class="hf-kicker">AI STRATEGY & PLANNING</div>', unsafe_allow_html=True)
st.title("AI Campaign Studio")
st.caption("Configure product, objective, audience, language, and duration to generate a grounded campaign.")

products = get_active_products()
brand = get_brand_profile()

product_options = {f"{p.product_id} — {p.product_name}": p.product_id for p in products}
option_labels = list(product_options.keys())
current_pid = st.session_state.get("selected_product_id")
default_idx = 0
for idx, label in enumerate(option_labels):
    if product_options[label] == current_pid:
        default_idx = idx
        break

if not products:
    st.warning("No Active products are available. Restore an archived product or add a new product in Product Library.")

left_panel, right_panel = st.columns([1.05, 1.0], gap="large")

with left_panel:
    st.subheader("Campaign Configuration")
    with st.form("campaign_config_form"):
        st.markdown('<div class="hf-section-label">1. Product & Objective</div>', unsafe_allow_html=True)
        selected_label = st.selectbox(
            "Verified Product",
            options=option_labels,
            index=default_idx if option_labels else None,
        )
        selected_pid = product_options[selected_label] if selected_label else ""
        selected_product = get_product_by_id(selected_pid)

        c1, c2 = st.columns(2)
        with c1:
            objective = st.selectbox("Campaign Objective", CAMPAIGN_OBJECTIVES)
            language = st.selectbox("Language Mode", CAMPAIGN_LANGUAGES)
            theme = st.selectbox("Campaign Theme", CAMPAIGN_THEMES)
        with c2:
            duration = st.selectbox("Duration (Days)", CAMPAIGN_DURATIONS, index=1)
            tone = st.selectbox("Marketing Tone", CAMPAIGN_TONES)
            start_date = st.date_input("Campaign Start Date", value=date.today())

        st.markdown('<div class="hf-section-label">2. Audience & Deliverables</div>', unsafe_allow_html=True)
        target_audience = st.text_input(
            "Target Audience",
            value=brand.target_audiences[0] if brand.target_audiences else "Luxury modest-fashion shoppers in UAE & GCC",
        )
        content_formats = st.multiselect(
            "Content Formats (Instagram)",
            options=CONTENT_FORMATS,
            default=CONTENT_FORMATS,
        )
        additional_instructions = st.text_area(
            "Additional Instructions (optional)",
            placeholder="e.g., Emphasize Dubai Design District home service appointments without inventing discounts.",
            height=84,
        )

        submitted = st.form_submit_button("Generate AI Campaign", type="primary", use_container_width=True)

    if submitted:
        st.session_state["selected_product_id"] = selected_pid
        st.session_state["campaign_start_date"] = start_date
        try:
            cfg = CampaignConfig(
                product_id=selected_pid,
                objective=objective,
                target_audience=target_audience,
                duration=duration,
                language=language,
                tone=tone,
                theme=theme,
                content_formats=content_formats or list(CONTENT_FORMATS),
                start_date=start_date,
                additional_instructions=additional_instructions,
            )
            with st.spinner("Generating grounded strategy, bilingual copy, and creative briefs..."):
                campaign = generate_campaign(
                    brand=brand,
                    product=selected_product,
                    config=cfg,
                )
            add_campaign(campaign, make_active=True)
            st.success(
                f"Generated '{campaign.campaign_name}' ({len(campaign.content_items)} items) "
                f"in {campaign.generation_time:.2f}s."
            )
        except AIClientError as err:
            st.error(f"{err.code}: {err.message}")
            if st.button("Load Cached Demo Campaign Instead"):
                load_demo_campaign_into_session()
                st.rerun()
        except Exception as exc:
            st.error(f"Validation error: {exc}")

with right_panel:
    st.subheader("Generated Strategy")
    active_camp = get_active_campaign()
    if not active_camp:
        st.markdown(
            """
            <div class="hf-panel">
                <div class="hf-kicker">AWAITING GENERATION</div>
                <h3 style="margin:6px 0;">Configure your campaign on the left</h3>
                <p style="color:#626B65; font-size:13.5px; margin-bottom:0;">
                    Your campaign title, editorial strategy, key messages, recommended formats,
                    and organic KPIs will appear here after generation.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        badge_html = render_status_badge(active_camp.status)
        fmt_badges = " ".join(render_format_badge(f) for f in active_camp.recommended_formats)
        st.markdown(
            f"""
            <div class="hf-panel">
                <div style="display:flex; justify-content:space-between; align-items:flex-start; gap:8px; flex-wrap:wrap;">
                    <div>
                        <div class="hf-kicker">ACTIVE STRATEGY BRIEF</div>
                        <h3 style="margin:4px 0 6px 0;">{html.escape(active_camp.campaign_name)}</h3>
                    </div>
                    <div>{badge_html}</div>
                </div>
                <p style="margin:8px 0 12px 0; line-height:1.6; color:#142D26; font-size:14px;">
                    {html.escape(active_camp.strategy)}
                </p>
                <div class="hf-chip-row">
                    <span class="hf-meta-chip"><strong>Product</strong> {html.escape(active_camp.product_name)}</span>
                    <span class="hf-meta-chip"><strong>Duration</strong> {active_camp.duration} days</span>
                    <span class="hf-meta-chip"><strong>Language</strong> {html.escape(active_camp.language)}</span>
                    <span class="hf-meta-chip"><strong>Tone</strong> {html.escape(active_camp.tone)}</span>
                    <span class="hf-meta-chip"><strong>Time</strong> {active_camp.generation_time:.2f}s</span>
                </div>
                <div style="margin-top:12px;">{fmt_badges}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        msg_items = "".join(f"<li>{html.escape(m)}</li>" for m in active_camp.key_messages)
        kpi_items = "".join(f"<li>{html.escape(k)}</li>" for k in active_camp.recommended_kpis)
        st.markdown(
            f"""
            <div class="hf-panel">
                <div class="hf-section-label" style="margin-top:0;">Key Marketing Messages</div>
                <ul style="margin:4px 0 12px 18px; color:#142D26; font-size:13.5px;">{msg_items}</ul>
                <div class="hf-section-label">CTA Strategy</div>
                <p style="margin:4px 0 12px 0; color:#626B65; font-size:13.5px;">{html.escape(active_camp.cta_strategy)}</p>
                <div class="hf-section-label">Recommended Organic KPIs</div>
                <ul style="margin:4px 0 0 18px; color:#142D26; font-size:13.5px;">{kpi_items}</ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

        nav1, nav2, nav3 = st.columns(3)
        with nav1:
            if st.button("Content Studio", use_container_width=True):
                st.switch_page("pages/04_content_studio.py")
        with nav2:
            if st.button("Creative Studio", use_container_width=True):
                st.switch_page("pages/05_creative_studio.py")
        with nav3:
            if st.button("Calendar", use_container_width=True):
                st.switch_page("pages/06_content_calendar.py")
