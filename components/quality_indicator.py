"""Reusable Quality Score & Claim Indicator component (UI-07)."""

from __future__ import annotations

import streamlit as st

from components.navigation import render_status_badge
from models.quality_review import QualityReview


def render_quality_indicator(review: QualityReview, review_status: str) -> None:
    """Display weighted Q score breakdown, semantic score bar, and flagged claims."""
    st.markdown(
        render_status_badge(review_status, critical_error=review.critical_error),
        unsafe_allow_html=True,
    )
    st.markdown(
        f"**Overall Quality Score ($Q$):** `{review.overall_score:.1f} / 100` — *{review.interpretation}*"
    )

    if review.critical_error or review.overall_score < 60:
        bar_color = "#B94A48"
    elif review.overall_score >= 90:
        bar_color = "#287A50"
    elif review.overall_score >= 75:
        bar_color = "#164B3B"
    else:
        bar_color = "#B58A3C"

    width_pct = max(0.0, min(100.0, review.overall_score))
    st.markdown(
        f"""
        <div class="hf-score-bar-track">
            <div class="hf-score-bar-fill" style="width:{width_pct:.1f}%; background-color:{bar_color};"></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Factual (30%)", f"{review.factual_score:.0f}")
    c2.metric("Brand (25%)", f"{review.brand_score:.0f}")
    c3.metric("Language (20%)", f"{review.language_score:.0f}")
    c4.metric("Relevance (15%)", f"{review.relevance_score:.0f}")
    c5.metric("Complete (10%)", f"{review.completeness_score:.0f}")

    if review.flagged_claims:
        for flag in review.flagged_claims:
            if review.critical_error:
                st.error(f"Flagged: {flag}")
            else:
                st.warning(f"Note: {flag}")
    else:
        st.success("No deterministic factual or promotional violations detected.")

    if review.recommendations:
        with st.expander("Improvement Suggestions"):
            for rec in review.recommendations:
                st.markdown(f"- {rec}")

    st.caption("Advisory indicator only: human review and approval are required prior to export use.")
