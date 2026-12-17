"""UI-08: Productivity Evaluation & Time-Savings Analytics (MOD-10)."""

from __future__ import annotations

import altair as alt
import pandas as pd
import streamlit as st

from core.session_manager import get_active_campaign, get_campaigns

st.markdown('<div class="hf-kicker">EFFICIENCY & MEASUREMENT</div>', unsafe_allow_html=True)
st.title("Productivity Evaluation")
st.caption("Measure AI generation speed, manual corrections, and estimated preparation time savings without unverified business claims.")

campaigns = get_campaigns()
active = get_active_campaign()

total_items = sum(len(c.content_items) for c in campaigns)
latest_gen_seconds = active.generation_time if active else 0.0
manual_edits = st.session_state.get("manual_corrections_count", 0)

m1, m2, m3, m4 = st.columns(4)
with m1:
    st.markdown(
        f'<div class="hf-kpi-card"><div class="hf-kpi-value">{len(campaigns):02d}</div>'
        '<div class="hf-kpi-footer"><span class="hf-kpi-label">Session Campaigns</span></div></div>',
        unsafe_allow_html=True,
    )
with m2:
    st.markdown(
        f'<div class="hf-kpi-card"><div class="hf-kpi-value">{total_items:02d}</div>'
        '<div class="hf-kpi-footer"><span class="hf-kpi-label">Content Items</span></div></div>',
        unsafe_allow_html=True,
    )
with m3:
    st.markdown(
        f'<div class="hf-kpi-card"><div class="hf-kpi-value">{latest_gen_seconds:.2f}s</div>'
        '<div class="hf-kpi-footer"><span class="hf-kpi-label">Active AI Time</span></div></div>',
        unsafe_allow_html=True,
    )
with m4:
    st.markdown(
        f'<div class="hf-kpi-card"><div class="hf-kpi-value">{manual_edits:02d}</div>'
        '<div class="hf-kpi-footer"><span class="hf-kpi-label">Manual Corrections</span></div></div>',
        unsafe_allow_html=True,
    )

st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
st.subheader("Marketing Productivity Calculator (Section 15.1–15.2)")

defaults = st.session_state.get(
    "productivity_inputs",
    {"manual_prep_minutes": 120.0, "human_review_minutes": 20.0, "campaigns_per_month": 4},
)

c1, c2, c3, c4 = st.columns(4)
with c1:
    manual_minutes = st.number_input(
        "Manual Prep Time Tm (min)",
        min_value=1.0,
        value=float(defaults["manual_prep_minutes"]),
        step=5.0,
    )
with c2:
    ai_gen_minutes = st.number_input(
        "AI Generation Time (min)",
        min_value=0.0,
        value=round(latest_gen_seconds / 60.0, 2) if latest_gen_seconds else 1.0,
        step=0.5,
    )
with c3:
    review_minutes = st.number_input(
        "Human Review & Edit Time (min)",
        min_value=0.0,
        value=float(defaults["human_review_minutes"]),
        step=5.0,
    )
with c4:
    monthly_campaigns = st.number_input(
        "Campaigns per Month",
        min_value=1,
        value=int(defaults["campaigns_per_month"]),
        step=1,
    )

st.session_state["productivity_inputs"] = {
    "manual_prep_minutes": manual_minutes,
    "human_review_minutes": review_minutes,
    "campaigns_per_month": monthly_campaigns,
}

ai_assisted_minutes = ai_gen_minutes + review_minutes
time_saved_minutes = manual_minutes - ai_assisted_minutes
pct_saved = (time_saved_minutes / manual_minutes) * 100.0 if manual_minutes > 0 else 0.0
monthly_hours_saved = (time_saved_minutes * monthly_campaigns) / 60.0

r1, r2, r3, r4 = st.columns(4)
r1.metric("AI-Assisted Time (Ta)", f"{ai_assisted_minutes:.1f} min")
r2.metric("Time Saved / Campaign (Ts)", f"{time_saved_minutes:.1f} min")
r3.metric("Time Reduction (Ps)", f"{pct_saved:.1f}%")
r4.metric("Monthly Hours Saved", f"{monthly_hours_saved:.1f} hrs")

comparison_df = pd.DataFrame(
    {
        "Workflow": ["Manual Workflow (Tm)", "AI-Assisted + Review (Ta)"],
        "Minutes": [manual_minutes, ai_assisted_minutes],
        "Color": ["#C5B69F", "#164B3B"],
    }
)

chart = (
    alt.Chart(comparison_df)
    .mark_bar(cornerRadiusTopLeft=8, cornerRadiusTopRight=8, size=56)
    .encode(
        x=alt.X("Workflow:N", sort=None, axis=alt.Axis(labelAngle=0, title=None, labelColor="#142D26")),
        y=alt.Y("Minutes:Q", axis=alt.Axis(title="Minutes per Campaign", gridColor="#E1E6E0", labelColor="#626B65", titleColor="#626B65")),
        color=alt.Color("Color:N", scale=None, legend=None),
        tooltip=["Workflow", "Minutes"],
    )
    .properties(height=280)
    .configure_view(strokeWidth=0)
    .configure(background="#FFFFFF")
)

st.altair_chart(chart, use_container_width=True)

st.caption(
    "Figures above represent content-preparation time comparisons only (Tm vs Ta) and do not claim "
    "unverified increases in sales or social engagement."
)
