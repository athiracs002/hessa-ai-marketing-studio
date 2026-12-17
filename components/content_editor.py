"""Reusable bilingual Content Editor with Arabic RTL preview and copy helper (UI-04)."""

from __future__ import annotations

from datetime import datetime, timezone
import html
import streamlit as st

from core.session_manager import increment_manual_corrections
from models.content import ContentItem


def render_content_editor(item: ContentItem, key_prefix: str) -> None:
    """Render editable English/Arabic captions, hashtags, and CTA for a ContentItem."""
    st.markdown(f"**Day {item.day_number} · {item.content_format} — {item.content_title}**")

    col_en, col_ar = st.columns(2)
    with col_en:
        new_en = st.text_area(
            "English Caption",
            value=item.caption_english or "",
            height=150,
            key=f"{key_prefix}_en_{item.content_id}",
        )
        if item.caption_english:
            with st.expander("Copy-ready English Text"):
                st.code(item.caption_english, language=None)

    with col_ar:
        new_ar = st.text_area(
            "Arabic Caption (العربية)",
            value=item.caption_arabic or "",
            height=150,
            key=f"{key_prefix}_ar_{item.content_id}",
        )
        if new_ar.strip():
            st.markdown(
                f'<div class="rtl-arabic">{html.escape(new_ar)}</div>',
                unsafe_allow_html=True,
            )
            with st.expander("Copy-ready Arabic Text"):
                st.code(new_ar, language=None)

    col_tags, col_cta = st.columns(2)
    with col_tags:
        hashtags_str = st.text_input(
            "Hashtags (space-separated)",
            value=" ".join(item.hashtags),
            key=f"{key_prefix}_tags_{item.content_id}",
        )
    with col_cta:
        new_cta = st.text_input(
            "Call to Action (CTA)",
            value=item.call_to_action,
            key=f"{key_prefix}_cta_{item.content_id}",
        )

    if st.button("Save Manual Edits", key=f"{key_prefix}_save_{item.content_id}", type="primary"):
        item.caption_english = new_en.strip() or None
        item.caption_arabic = new_ar.strip() or None
        item.hashtags = [
            tag if tag.startswith("#") else f"#{tag}"
            for tag in hashtags_str.split()
            if tag.strip()
        ]
        if new_cta.strip():
            item.call_to_action = new_cta.strip()
        item.updated_at = datetime.now(timezone.utc)
        increment_manual_corrections(1)
        st.success("Manual changes saved and recorded in productivity metrics.")
