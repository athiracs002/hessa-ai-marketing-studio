"""Reusable luxury catalogue Product Card and List Row components (UI-02)."""

from __future__ import annotations

import html
from typing import Optional

import streamlit as st

from models.product import Product
from services.image_service import image_ref_to_display_src


def _build_placeholder_html(product: Product) -> str:
    """Return neutral luxury placeholder HTML when no product image is available."""
    collection = product.collection or product.category
    return (
        '<div class="hf-product-placeholder">'
        '<div class="hf-product-placeholder-icon">H</div>'
        f'<div class="hf-kicker" style="margin-bottom:4px;">{html.escape(product.category)}</div>'
        f'<div style="font-size:12.5px; color:#626B65;">{html.escape(collection)}</div>'
        '<div style="font-size:11px; color:#8A918C; margin-top:6px;">No photograph added</div>'
        "</div>"
    )


def _render_card_media_html(product: Product) -> str:
    """Return 3:4 image container HTML with safe placeholder fallback."""
    src = image_ref_to_display_src(product.image_url)
    placeholder = _build_placeholder_html(product)
    if not src:
        return f'<div class="hf-product-frame">{placeholder}</div>'
    escaped_src = html.escape(src, quote=True)
    escaped_alt = html.escape(product.product_name, quote=True)
    return (
        '<div class="hf-product-frame">'
        f'<img src="{escaped_src}" alt="{escaped_alt}" loading="lazy" '
        'onerror="this.style.display=\'none\'; this.nextElementSibling.style.display=\'flex\';"/>'
        f'<div style="display:none; width:100%; height:100%;">{placeholder}</div>'
        "</div>"
    )


def _status_badge_html(status: str) -> str:
    if status == "Archived":
        return '<span class="hf-badge hf-badge-draft">Archived</span>'
    return '<span class="hf-badge hf-badge-approved">Active</span>'


def render_product_card(
    product: Product,
    is_selected: bool = False,
) -> Optional[str]:
    """Render a 3:4 catalogue product card with Create Campaign button and three-dot action menu.

    Returns an action string: 'create_campaign', 'view', 'edit', 'change_image', 'toggle_archive', 'delete', or None.
    """
    price_text = (
        f"{product.price:,.0f} {product.currency}"
        if product.price is not None
        else "Price on request"
    )
    collection_text = product.collection or "Core Collection"
    card_cls = "hf-card hf-card-selected" if is_selected else "hf-card"
    media_html = _render_card_media_html(product)
    status_badge = _status_badge_html(product.status)
    extra_count = len(product.additional_images)
    gallery_note = (
        f'<span class="hf-meta-chip"><strong>Photos</strong> {1 + extra_count}</span>'
        if product.image_url and extra_count > 0
        else ""
    )

    st.markdown(
        f"""
        <div class="{card_cls}" style="padding:16px 18px; margin-bottom:10px;">
            {media_html}
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:6px;">
                <span class="hf-kicker" style="margin-bottom:0;">{html.escape(product.category)}</span>
                {status_badge}
            </div>
            <h3 style="margin:0 0 4px 0; min-height:44px;">{html.escape(product.product_name)}</h3>
            <div style="font-size:12.5px; color:#626B65; margin-bottom:8px;">
                {html.escape(collection_text)} · <code>{html.escape(product.product_id)}</code>
            </div>
            <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap;">
                <span style="font-family:'Playfair Display',Georgia,serif; font-size:18px; font-weight:600; color:#142D26;">
                    {html.escape(price_text)}
                </span>
                {gallery_note}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    action: Optional[str] = None
    col_main, col_view, col_menu = st.columns([2.2, 1.15, 0.7])
    with col_main:
        if st.button(
            "Create Campaign",
            key=f"card_campaign_{product.product_id}",
            type="primary",
            use_container_width=True,
            disabled=(product.status == "Archived"),
            help="Restore product to Active to create a new campaign"
            if product.status == "Archived"
            else "Select this product and open Campaign Studio",
        ):
            action = "create_campaign"
    with col_view:
        if st.button(
            "Details",
            key=f"card_view_{product.product_id}",
            use_container_width=True,
        ):
            action = "view"
    with col_menu:
        with st.popover("⋮", use_container_width=True):
            if st.button("View details", key=f"menu_view_{product.product_id}", use_container_width=True):
                action = "view"
            if st.button("Edit product", key=f"menu_edit_{product.product_id}", use_container_width=True):
                action = "edit"
            if st.button("Change image", key=f"menu_img_{product.product_id}", use_container_width=True):
                action = "change_image"
            archive_label = (
                "Restore to Active" if product.status == "Archived" else "Archive product"
            )
            if st.button(archive_label, key=f"menu_arch_{product.product_id}", use_container_width=True):
                action = "toggle_archive"
            if st.button("Delete product", key=f"menu_del_{product.product_id}", use_container_width=True):
                action = "delete"

    return action


def render_product_list_row(
    product: Product,
    is_selected: bool = False,
) -> Optional[str]:
    """Render a compact horizontal catalogue row for List View with full action menu."""
    price_text = (
        f"{product.price:,.0f} {product.currency}"
        if product.price is not None
        else "Price on request"
    )
    src = image_ref_to_display_src(product.image_url)
    if src:
        thumb_html = f'<div class="hf-product-list-thumb"><img src="{html.escape(src, quote=True)}" alt="{html.escape(product.product_name, quote=True)}" loading="lazy"/></div>'
    else:
        thumb_html = '<div class="hf-product-list-thumb"><span style="font-family:\'Playfair Display\',Georgia,serif; color:#164B3B; font-size:18px;">H</span></div>'

    status_badge = _status_badge_html(product.status)
    collection_text = product.collection or "Core Collection"
    row_cls = "hf-card hf-card-selected" if is_selected else "hf-card"

    col_info, col_actions = st.columns([3.2, 1.8], gap="medium")
    with col_info:
        st.markdown(
            f"""
            <div class="{row_cls}" style="padding:14px 16px; margin-bottom:8px; display:flex; align-items:center; gap:14px;">
                {thumb_html}
                <div style="min-width:0; flex:1;">
                    <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin-bottom:4px;">
                        <span class="hf-kicker" style="margin-bottom:0;">{html.escape(product.category)}</span>
                        {status_badge}
                        <span style="font-size:12px; color:#8A918C;"><code>{html.escape(product.product_id)}</code></span>
                    </div>
                    <h3 style="margin:0 0 4px 0;">{html.escape(product.product_name)}</h3>
                    <div style="font-size:12.5px; color:#626B65;">
                        {html.escape(collection_text)} · <strong>{html.escape(price_text)}</strong>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    action: Optional[str] = None
    with col_actions:
        st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
        b1, b2, b3 = st.columns([1.7, 1.1, 0.7])
        with b1:
            if st.button(
                "Create Campaign",
                key=f"list_campaign_{product.product_id}",
                type="primary",
                use_container_width=True,
                disabled=(product.status == "Archived"),
            ):
                action = "create_campaign"
        with b2:
            if st.button("Details", key=f"list_view_{product.product_id}", use_container_width=True):
                action = "view"
        with b3:
            with st.popover("⋮", use_container_width=True):
                if st.button("View details", key=f"lmenu_view_{product.product_id}", use_container_width=True):
                    action = "view"
                if st.button("Edit product", key=f"lmenu_edit_{product.product_id}", use_container_width=True):
                    action = "edit"
                if st.button("Change image", key=f"lmenu_img_{product.product_id}", use_container_width=True):
                    action = "change_image"
                archive_label = (
                    "Restore to Active" if product.status == "Archived" else "Archive product"
                )
                if st.button(archive_label, key=f"lmenu_arch_{product.product_id}", use_container_width=True):
                    action = "toggle_archive"
                if st.button("Delete product", key=f"lmenu_del_{product.product_id}", use_container_width=True):
                    action = "delete"

    return action
