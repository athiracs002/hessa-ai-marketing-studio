"""Shared UI header, sidebar branding, image helpers, and CSS injection."""

from __future__ import annotations

import base64
import html
from functools import lru_cache
import streamlit as st

from core.config import ASSETS_DIR, get_config
from core.session_manager import get_active_campaign, get_product_by_id, init_session_state


@lru_cache(maxsize=2)
def get_hero_image_data_uri() -> str:
    """Return base64 data URI for the local editorial hero portrait if present."""
    img_path = ASSETS_DIR / "hero_editorial.jpg"
    if not img_path.exists():
        return ""
    encoded = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def apply_luxury_theme() -> None:
    """Inject editorial CSS stylesheet once per page render."""
    css_path = ASSETS_DIR / "styles.css"
    if css_path.exists():
        css = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_sidebar_context() -> None:
    """Display HESSA AI wordmark and active session status pills."""
    init_session_state()
    config = get_config()
    with st.sidebar:
        st.markdown(
            """
            <div class="hf-brand-lockup">
                <div class="hf-wordmark">HESSA AI.</div>
                <div class="hf-wordmark-sub">Marketing Workspace</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected_id = st.session_state.get("selected_product_id")
        selected_product = get_product_by_id(selected_id)
        if selected_product:
            st.markdown(
                f"""
                <div class="hf-sidebar-pill">
                    <div class="hf-sidebar-pill-label">Selected Product</div>
                    <strong>{html.escape(selected_product.product_name)}</strong>
                    <div style="color:#626B65; font-size:11.5px;">{html.escape(selected_product.product_id)} · {html.escape(selected_product.category)}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        active_camp = get_active_campaign()
        if active_camp:
            label = "Sample Demo" if active_camp.is_sample_demo else "AI Campaign"
            st.markdown(
                f"""
                <div class="hf-sidebar-pill">
                    <div class="hf-sidebar-pill-label">Active {html.escape(label)}</div>
                    <strong>{html.escape(active_camp.campaign_name)}</strong>
                    <div style="color:#626B65; font-size:11.5px;">{active_camp.duration}-day · {html.escape(active_camp.status.upper())}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        if config.gemini_api_key:
            st.markdown(
                f"""
                <div class="hf-sidebar-pill">
                    <div class="hf-sidebar-pill-label">AI Engine</div>
                    <span class="hf-status-dot hf-dot-live"></span>
                    <span>Connected · <code>{html.escape(config.gemini_model)}</code></span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                """
                <div class="hf-sidebar-pill">
                    <div class="hf-sidebar-pill-label">AI Engine</div>
                    <span class="hf-status-dot hf-dot-demo"></span>
                    <span>Offline / Demo Mode</span>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_status_badge(status: str, critical_error: bool = False) -> str:
    """Return accessible HTML badge combining text label and semantic colour."""
    if critical_error:
        return '<span class="hf-badge hf-badge-critical">Critical Error</span>'
    mapping = {
        "draft": ("hf-badge-draft", "Draft"),
        "reviewed": ("hf-badge-reviewed", "In review"),
        "approved": ("hf-badge-approved", "Approved"),
    }
    css_cls, label = mapping.get(status.lower(), ("hf-badge-draft", html.escape(status.title())))
    return f'<span class="hf-badge {css_cls}">{label}</span>'


def render_format_badge(content_format: str) -> str:
    """Return subtle format-differentiated badge (Reels/Posts/Carousels/Stories)."""
    mapping = {
        "reel": "hf-fmt-reel",
        "post": "hf-fmt-post",
        "carousel": "hf-fmt-carousel",
        "story": "hf-fmt-story",
    }
    css_cls = mapping.get(content_format.lower(), "hf-fmt-post")
    return f'<span class="hf-fmt-badge {css_cls}">{html.escape(content_format)}</span>'
