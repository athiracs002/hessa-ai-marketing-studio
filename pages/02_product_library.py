"""UI-02: Product Library — Complete CRUD & Persistent Image Management (MOD-03)."""

from __future__ import annotations

from datetime import date
import html
from typing import List, Optional

import streamlit as st

from components.product_card import render_product_card, render_product_list_row
from core.config import get_config
from core.constants import (
    ALLOWED_IMAGE_EXTENSIONS,
    PRODUCT_AVAILABILITY_OPTIONS,
    PRODUCT_CATEGORIES,
    PRODUCT_CURRENCIES,
    PRODUCT_SORT_OPTIONS,
    PRODUCT_STATUSES,
)
from core.session_manager import get_campaigns, get_product_by_id, get_products
from models.product import Product
from services.image_service import (
    image_ref_to_display_src,
    is_http_url,
    probe_image_url,
    save_uploaded_image,
    validate_image_bytes,
)
from services.product_service import (
    create_product,
    delete_product,
    filter_and_sort_products,
    generate_next_product_id,
    get_campaign_references,
    set_product_status,
    update_product,
)


def _render_preview_image(image_ref: Optional[str], caption: str = "") -> None:
    """Display a safe image preview or neutral unavailable notice."""
    src = image_ref_to_display_src(image_ref)
    if not src:
        st.markdown(
            '<div class="hf-panel" style="padding:18px; text-align:center; color:#626B65;">'
            "No photograph selected or image unavailable.</div>",
            unsafe_allow_html=True,
        )
        return
    st.image(src, caption=caption or None, use_container_width=True)


@st.dialog("Add New Product", width="large")
def _open_create_dialog() -> None:
    products = get_products()
    auto_id = generate_next_product_id(products)

    st.caption("All required fields marked with `*` are validated before saving to the persistent catalog.")

    c1, c2 = st.columns(2)
    with c1:
        st.text_input("Product ID (Auto-generated)*", value=auto_id, disabled=True)
        p_name = st.text_input("Product Name*", placeholder="e.g., Zainah Cut Silk Abaya - Emerald")
        cat_choice = st.selectbox("Category*", options=PRODUCT_CATEGORIES)
        custom_cat = (
            st.text_input("Specify Category*", placeholder="e.g., Bridal Couture")
            if cat_choice == "Other"
            else ""
        )
        p_col = st.text_input("Collection (optional)", placeholder="e.g., Ramadan Edit")
        p_avail = st.selectbox(
            "Availability (optional)",
            options=PRODUCT_AVAILABILITY_OPTIONS,
            format_func=lambda x: "Unspecified" if x == "" else x,
        )

    with c2:
        p_price_str = st.text_input("Price (optional numeric)", placeholder="e.g., 2400")
        p_curr = st.selectbox("Currency*", options=PRODUCT_CURRENCIES, index=0)
        p_colour = st.text_input("Colour (optional)", placeholder="e.g., Forest Green")
        p_mat = st.text_input("Material (optional)", placeholder="e.g., Cotton Silk")
        p_status = st.selectbox("Status*", options=PRODUCT_STATUSES, index=0)
        p_url = st.text_input(
            "Official Product URL (optional)",
            placeholder="https://www.hessafalasi.com/products/...",
        )

    p_desc = st.text_area(
        "Description*",
        placeholder="Verified product silhouette, craftsmanship details, and styling context...",
        height=100,
    )

    st.markdown('<div class="hf-section-label">Product Photographs</div>', unsafe_allow_html=True)
    img_tab_upload, img_tab_url = st.tabs(["Upload Image Files", "Use Image URL"])

    uploaded_primary = None
    uploaded_extras: list = []
    with img_tab_upload:
        uploaded_primary = st.file_uploader(
            "Primary Product Image (JPG, JPEG, PNG, WebP · max 10 MB)",
            type=list(ALLOWED_IMAGE_EXTENSIONS),
            key="create_primary_upload",
        )
        if uploaded_primary is not None:
            try:
                raw_primary = uploaded_primary.getvalue()
                validate_image_bytes(raw_primary)
                st.image(raw_primary, caption="Primary Image Preview", width=220)
            except ValueError as err:
                st.error(str(err))

        uploaded_extras = st.file_uploader(
            "Additional Gallery Images (optional, multiple)",
            type=list(ALLOWED_IMAGE_EXTENSIONS),
            accept_multiple_files=True,
            key="create_extra_upload",
        )
        if uploaded_extras:
            prev_cols = st.columns(min(len(uploaded_extras), 4))
            for idx, extra_file in enumerate(uploaded_extras):
                with prev_cols[idx % len(prev_cols)]:
                    try:
                        raw_ex = extra_file.getvalue()
                        validate_image_bytes(raw_ex)
                        st.image(raw_ex, caption=extra_file.name, use_container_width=True)
                    except ValueError as err:
                        st.error(f"{extra_file.name}: {err}")

    with img_tab_url:
        primary_url_input = st.text_input(
            "Primary Image URL (HTTP/HTTPS)",
            placeholder="https://cdn.shopify.com/...",
            key="create_primary_url",
        )
        if primary_url_input.strip():
            if not is_http_url(primary_url_input):
                st.error("Enter a valid HTTP or HTTPS image URL.")
            else:
                if st.button("Verify & Preview URL", key="create_probe_url"):
                    ok, msg = probe_image_url(primary_url_input)
                    if ok:
                        st.success(msg)
                    else:
                        st.warning(msg)
                st.image(primary_url_input.strip(), caption="URL Preview", width=220)

        extra_urls_text = st.text_area(
            "Additional Image URLs (one per line, optional)",
            placeholder="https://cdn.shopify.com/...\nhttps://cdn.shopify.com/...",
            height=70,
            key="create_extra_urls",
        )

    b_save, b_cancel = st.columns(2)
    with b_save:
        save_clicked = st.button("Save Product", type="primary", use_container_width=True)
    with b_cancel:
        if st.button("Cancel", use_container_width=True):
            st.rerun()

    if save_clicked:
        try:
            final_category = custom_cat.strip() if cat_choice == "Other" else cat_choice
            price_val: Optional[float] = None
            if p_price_str.strip():
                price_val = float(p_price_str.strip())

            primary_ref: Optional[str] = None
            if uploaded_primary is not None:
                primary_ref = save_uploaded_image(uploaded_primary.getvalue(), auto_id)
            elif primary_url_input.strip():
                if not is_http_url(primary_url_input):
                    raise ValueError("Primary Image URL must be a valid HTTP or HTTPS URL.")
                primary_ref = primary_url_input.strip()

            extra_refs: List[str] = []
            for extra_file in uploaded_extras or []:
                saved_ex = save_uploaded_image(extra_file.getvalue(), auto_id)
                if primary_ref is None:
                    primary_ref = saved_ex
                else:
                    extra_refs.append(saved_ex)

            for line in (extra_urls_text or "").splitlines():
                candidate_url = line.strip()
                if not candidate_url:
                    continue
                if not is_http_url(candidate_url):
                    raise ValueError(f"Invalid additional image URL: {candidate_url}")
                if primary_ref is None:
                    primary_ref = candidate_url
                elif candidate_url != primary_ref and candidate_url not in extra_refs:
                    extra_refs.append(candidate_url)

            new_product = Product(
                product_id=auto_id,
                product_name=p_name,
                category=final_category,
                collection=p_col or None,
                description=p_desc,
                price=price_val,
                currency=p_curr,
                colour=p_colour or None,
                material=p_mat or None,
                product_url=p_url or None,
                image_url=primary_ref,
                additional_images=extra_refs,
                availability=p_avail or None,
                status=p_status,  # type: ignore[arg-type]
                verification_date=date.today(),
            )
            create_product(products, new_product)
            st.session_state["selected_product_id"] = new_product.product_id
            st.session_state["pl_flash_success"] = (
                f"Created product {new_product.product_id} — {new_product.product_name}."
            )
            st.rerun()
        except Exception as exc:
            st.error(f"Could not create product: {exc}")


@st.dialog("Product Details", width="large")
def _open_detail_dialog(product: Product, allow_mutations: bool) -> None:
    gallery = product.all_images
    col_gal, col_meta = st.columns([1.05, 1.2], gap="large")

    with col_gal:
        if gallery:
            selected_img_idx = st.session_state.get(f"detail_gal_{product.product_id}", 0)
            if selected_img_idx >= len(gallery):
                selected_img_idx = 0
            _render_preview_image(
                gallery[selected_img_idx],
                caption=f"Photo {selected_img_idx + 1} of {len(gallery)}",
            )
            if len(gallery) > 1:
                thumb_cols = st.columns(min(len(gallery), 4))
                for idx, img_ref in enumerate(gallery):
                    with thumb_cols[idx % len(thumb_cols)]:
                        src = image_ref_to_display_src(img_ref)
                        if src:
                            st.image(src, use_container_width=True)
                        if st.button(
                            "Primary" if idx == 0 else f"View {idx + 1}",
                            key=f"gal_btn_{product.product_id}_{idx}",
                            use_container_width=True,
                        ):
                            st.session_state[f"detail_gal_{product.product_id}"] = idx
                            st.rerun()
        else:
            _render_preview_image(None)

    with col_meta:
        price_text = (
            f"{product.price:,.0f} {product.currency}"
            if product.price is not None
            else "Price on request"
        )
        st.markdown(f'<div class="hf-kicker">{html.escape(product.category)}</div>', unsafe_allow_html=True)
        st.subheader(product.product_name)
        st.markdown(f"**{price_text}** · Status: `{product.status}` · ID: `{product.product_id}`")
        st.write(product.description)
        st.markdown(
            f"""
            <div class="hf-chip-row">
                <span class="hf-meta-chip"><strong>Collection</strong> {html.escape(product.collection or "Not specified")}</span>
                <span class="hf-meta-chip"><strong>Colour</strong> {html.escape(product.colour or "Not specified")}</span>
                <span class="hf-meta-chip"><strong>Material</strong> {html.escape(product.material or "Not specified")}</span>
                <span class="hf-meta-chip"><strong>Availability</strong> {html.escape(product.availability or "Unspecified")}</span>
                <span class="hf-meta-chip"><strong>Created</strong> {product.created_date.strftime("%Y-%m-%d")}</span>
                <span class="hf-meta-chip"><strong>Updated</strong> {product.updated_date.strftime("%Y-%m-%d")}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if product.product_url:
            st.markdown(
                f'<div style="margin-top:12px;"><a class="hf-link-pill" href="{html.escape(product.product_url)}" target="_blank">View Official Hessa Falasi Source ↗</a></div>',
                unsafe_allow_html=True,
            )

    st.divider()
    a1, a2, a3, a4 = st.columns(4)
    with a1:
        if st.button(
            "Create Campaign",
            key=f"det_camp_{product.product_id}",
            type="primary",
            use_container_width=True,
            disabled=(product.status == "Archived"),
        ):
            st.session_state["selected_product_id"] = product.product_id
            st.switch_page("pages/03_campaign_studio.py")
    with a2:
        if st.button(
            "Edit Product",
            key=f"det_edit_{product.product_id}",
            use_container_width=True,
            disabled=not allow_mutations,
        ):
            st.session_state["pl_pending_dialog"] = ("edit", product.product_id)
            st.rerun()
    with a3:
        arch_lbl = "Restore" if product.status == "Archived" else "Archive"
        if st.button(
            arch_lbl,
            key=f"det_arch_{product.product_id}",
            use_container_width=True,
            disabled=not allow_mutations,
        ):
            new_status = "Active" if product.status == "Archived" else "Archived"
            set_product_status(get_products(), product.product_id, new_status)
            st.session_state["pl_flash_success"] = f"Updated {product.product_id} status to {new_status}."
            st.rerun()
    with a4:
        if st.button(
            "Delete",
            key=f"det_del_{product.product_id}",
            use_container_width=True,
            disabled=not allow_mutations,
        ):
            st.session_state["pl_pending_dialog"] = ("delete", product.product_id)
            st.rerun()


@st.dialog("Edit Product & Images", width="large")
def _open_edit_dialog(product: Product, focus_images: bool = False) -> None:
    products = get_products()
    st.caption(f"Editing `{product.product_id}` — changes persist across restarts without modifying past campaigns.")

    if not focus_images:
        c1, c2 = st.columns(2)
        with c1:
            p_name = st.text_input("Product Name*", value=product.product_name)
            cat_options = list(PRODUCT_CATEGORIES)
            if product.category not in cat_options:
                cat_options.insert(0, product.category)
            cat_choice = st.selectbox(
                "Category*",
                options=cat_options,
                index=cat_options.index(product.category),
            )
            custom_cat = (
                st.text_input("Specify Category*", value="")
                if cat_choice == "Other"
                else ""
            )
            p_col = st.text_input("Collection (optional)", value=product.collection or "")
            avail_idx = (
                PRODUCT_AVAILABILITY_OPTIONS.index(product.availability)
                if product.availability in PRODUCT_AVAILABILITY_OPTIONS
                else 0
            )
            p_avail = st.selectbox(
                "Availability (optional)",
                options=PRODUCT_AVAILABILITY_OPTIONS,
                index=avail_idx,
                format_func=lambda x: "Unspecified" if x == "" else x,
            )

        with c2:
            p_price_str = st.text_input(
                "Price (optional numeric)",
                value=str(product.price) if product.price is not None else "",
            )
            curr_options = list(PRODUCT_CURRENCIES)
            curr_val = product.currency or "AED"
            if curr_val not in curr_options:
                curr_options.insert(0, curr_val)
            p_curr = st.selectbox(
                "Currency*",
                options=curr_options,
                index=curr_options.index(curr_val),
            )
            p_colour = st.text_input("Colour (optional)", value=product.colour or "")
            p_mat = st.text_input("Material (optional)", value=product.material or "")
            p_status = st.selectbox(
                "Status*",
                options=PRODUCT_STATUSES,
                index=PRODUCT_STATUSES.index(product.status),
            )
            p_url = st.text_input("Official Product URL (optional)", value=product.product_url or "")

        p_desc = st.text_area("Description*", value=product.description, height=95)
    else:
        p_name = product.product_name
        cat_choice = product.category
        custom_cat = ""
        p_col = product.collection or ""
        p_avail = product.availability or ""
        p_price_str = str(product.price) if product.price is not None else ""
        p_curr = product.currency or "AED"
        p_colour = product.colour or ""
        p_mat = product.material or ""
        p_status = product.status
        p_url = product.product_url or ""
        p_desc = product.description

    st.markdown('<div class="hf-section-label">Manage Existing & New Photographs</div>', unsafe_allow_html=True)
    existing_images = product.all_images
    kept_images: List[str] = []
    chosen_primary: Optional[str] = product.image_url

    if existing_images:
        img_cols = st.columns(min(len(existing_images), 4))
        remove_flags: dict[int, bool] = {}
        for idx, ref in enumerate(existing_images):
            with img_cols[idx % len(img_cols)]:
                src = image_ref_to_display_src(ref)
                if src:
                    st.image(src, caption="Primary" if idx == 0 else f"Photo {idx + 1}", use_container_width=True)
                else:
                    st.warning("Unavailable")
                remove_flags[idx] = st.checkbox("Remove", key=f"rm_img_{product.product_id}_{idx}")

        remaining = [ref for idx, ref in enumerate(existing_images) if not remove_flags.get(idx)]
        if remaining:
            primary_options = [f"Photo {i + 1}: {r[:38]}..." if len(r) > 38 else f"Photo {i + 1}: {r}" for i, r in enumerate(remaining)]
            selected_prim_idx = st.selectbox(
                "Select Primary Product Image",
                options=range(len(remaining)),
                format_func=lambda i: primary_options[i],
                index=0,
                key=f"prim_sel_{product.product_id}",
            )
            chosen_primary = remaining[selected_prim_idx]
            kept_images = [r for i, r in enumerate(remaining) if i != selected_prim_idx]
        else:
            chosen_primary = None
            kept_images = []
    else:
        st.caption("This product currently has no saved photographs.")

    t_up, t_url = st.tabs(["Upload Replacement / Additional Files", "Set / Add Image URLs"])
    with t_up:
        rep_primary_file = st.file_uploader(
            "Upload New Primary Image (replaces primary when provided)",
            type=list(ALLOWED_IMAGE_EXTENSIONS),
            key=f"edit_prim_up_{product.product_id}",
        )
        if rep_primary_file is not None:
            try:
                raw_rep = rep_primary_file.getvalue()
                validate_image_bytes(raw_rep)
                st.image(raw_rep, caption="New Primary Preview", width=200)
            except ValueError as err:
                st.error(str(err))

        add_extra_files = st.file_uploader(
            "Add Additional Gallery Images",
            type=list(ALLOWED_IMAGE_EXTENSIONS),
            accept_multiple_files=True,
            key=f"edit_extra_up_{product.product_id}",
        )

    with t_url:
        new_primary_url = st.text_input(
            "Set Primary Image URL (optional, overrides primary selection when filled)",
            value="",
            placeholder="https://cdn.shopify.com/...",
            key=f"edit_prim_url_{product.product_id}",
        )
        if new_primary_url.strip():
            if not is_http_url(new_primary_url):
                st.error("Please enter a valid HTTP or HTTPS URL.")
            else:
                if st.button("Verify URL", key=f"edit_probe_{product.product_id}"):
                    ok, msg = probe_image_url(new_primary_url)
                    if ok:
                        st.success(msg)
                    else:
                        st.warning(msg)
                st.image(new_primary_url.strip(), caption="Primary URL Preview", width=200)

        new_extra_urls = st.text_area(
            "Add Additional Image URLs (one per line)",
            height=65,
            key=f"edit_extra_urls_{product.product_id}",
        )

    c_save, c_cancel = st.columns(2)
    with c_save:
        save_changes = st.button("Save Changes", type="primary", use_container_width=True)
    with c_cancel:
        if st.button("Cancel", key=f"edit_cancel_{product.product_id}", use_container_width=True):
            st.rerun()

    if save_changes:
        try:
            final_cat = custom_cat.strip() if cat_choice == "Other" else cat_choice
            price_val = float(p_price_str.strip()) if p_price_str.strip() else None

            final_primary = chosen_primary
            final_extras = list(kept_images)

            if rep_primary_file is not None:
                saved_rep = save_uploaded_image(rep_primary_file.getvalue(), product.product_id)
                if final_primary and final_primary not in final_extras:
                    final_extras.insert(0, final_primary)
                final_primary = saved_rep
            elif new_primary_url.strip():
                if not is_http_url(new_primary_url):
                    raise ValueError("Primary Image URL must be HTTP or HTTPS.")
                if final_primary and final_primary != new_primary_url.strip() and final_primary not in final_extras:
                    final_extras.insert(0, final_primary)
                final_primary = new_primary_url.strip()

            for extra_f in add_extra_files or []:
                saved_ex = save_uploaded_image(extra_f.getvalue(), product.product_id)
                if final_primary is None:
                    final_primary = saved_ex
                elif saved_ex not in final_extras:
                    final_extras.append(saved_ex)

            for line in (new_extra_urls or "").splitlines():
                u = line.strip()
                if not u:
                    continue
                if not is_http_url(u):
                    raise ValueError(f"Invalid additional image URL: {u}")
                if final_primary is None:
                    final_primary = u
                elif u != final_primary and u not in final_extras:
                    final_extras.append(u)

            updated = Product(
                product_id=product.product_id,
                product_name=p_name,
                category=final_cat,
                collection=p_col or None,
                description=p_desc,
                price=price_val,
                currency=p_curr,
                colour=p_colour or None,
                material=p_mat or None,
                product_url=p_url or None,
                image_url=final_primary,
                additional_images=final_extras,
                availability=p_avail or None,
                status=p_status,  # type: ignore[arg-type]
                verification_date=product.verification_date,
                created_date=product.created_date,
            )
            update_product(products, updated)
            st.session_state["pl_flash_success"] = f"Saved changes to {updated.product_id} — {updated.product_name}."
            st.rerun()
        except Exception as exc:
            st.error(f"Could not update product: {exc}")


@st.dialog("Confirm Product Deletion")
def _open_delete_dialog(product: Product) -> None:
    products = get_products()
    campaigns = get_campaigns()
    refs = get_campaign_references(product.product_id, campaigns)

    _render_preview_image(product.image_url, caption=f"{product.product_name} ({product.product_id})")
    st.warning(
        f"You are about to permanently delete **{product.product_name}** (`{product.product_id}`). "
        "This removes the product from the catalog and cleans up any unshared uploaded images."
    )

    if refs:
        ref_names = ", ".join(c.campaign_name for c in refs[:3])
        st.info(
            f"**Recommendation:** This product is referenced by **{len(refs)} existing campaign(s)** "
            f"({ref_names}). Archiving is recommended instead of permanent deletion so it remains linked cleanly. "
            "Existing campaigns and generated content will NOT be deleted either way."
        )

    cols = st.columns(3 if refs else 2)
    with cols[0]:
        if st.button("Cancel", use_container_width=True):
            st.rerun()
    if refs:
        with cols[1]:
            if st.button("Archive Instead", type="primary", use_container_width=True):
                set_product_status(products, product.product_id, "Archived")
                st.session_state["pl_flash_success"] = (
                    f"Archived {product.product_name} ({product.product_id}) while preserving campaign references."
                )
                st.rerun()
        del_col = cols[2]
    else:
        del_col = cols[1]

    with del_col:
        if st.button(
            "Confirm Delete",
            type="secondary" if refs else "primary",
            use_container_width=True,
        ):
            ok, msg = delete_product(products, product.product_id)
            if ok:
                if st.session_state.get("selected_product_id") == product.product_id:
                    remaining_active = [p for p in products if p.status == "Active"]
                    st.session_state["selected_product_id"] = (
                        remaining_active[0].product_id if remaining_active else None
                    )
                st.session_state["pl_flash_success"] = msg
                st.rerun()
            else:
                st.error(msg)


# --- Page Entry & Pending Dialog Dispatch ---
config = get_config()
allow_mutations = config.allow_product_mutations
products = get_products()

if "pl_flash_success" in st.session_state:
    st.success(st.session_state.pop("pl_flash_success"))

pending = st.session_state.pop("pl_pending_dialog", None)
if pending:
    action_kind, target_pid = pending
    target_prod = get_product_by_id(target_pid)
    if target_prod:
        if action_kind == "view":
            _open_detail_dialog(target_prod, allow_mutations=allow_mutations)
        elif action_kind == "edit" and allow_mutations:
            _open_edit_dialog(target_prod, focus_images=False)
        elif action_kind == "change_image" and allow_mutations:
            _open_edit_dialog(target_prod, focus_images=True)
        elif action_kind == "delete" and allow_mutations:
            _open_delete_dialog(target_prod)

# --- Editorial Header ---
active_count = sum(1 for p in products if p.status == "Active")
archived_count = sum(1 for p in products if p.status == "Archived")

h_left, h_right = st.columns([2.6, 1.0])
with h_left:
    st.markdown('<div class="hf-kicker">VERIFIED CATALOGUE & ASSET WORKSPACE</div>', unsafe_allow_html=True)
    st.title("Product Library")
    st.caption(
        f"Manage verified Hessa Falasi products and imagery · **{len(products)} total** "
        f"({active_count} Active, {archived_count} Archived)."
    )
with h_right:
    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
    if st.button(
        "+ Add Product",
        type="primary",
        use_container_width=True,
        disabled=not allow_mutations,
        help="Read-only deployment mode enabled" if not allow_mutations else "Create a new product record",
    ):
        _open_create_dialog()

if not allow_mutations:
    st.info("Catalog modification controls are disabled in read-only deployment mode (`ALLOW_PRODUCT_MUTATIONS=false`).")

# --- Search, Filter & Sort Controls ---
c_search, c_col, c_status, c_sort, c_view = st.columns([1.8, 1.15, 0.95, 1.15, 0.9])
with c_search:
    query = st.text_input("Search", placeholder="Search name, ID, colour, material...", label_visibility="collapsed")
with c_col:
    collections = ["All"] + sorted({p.collection for p in products if p.collection})
    selected_col = st.selectbox("Collection", collections, label_visibility="collapsed")
with c_status:
    status_filter = st.selectbox("Status", ["Active", "Archived", "All"], label_visibility="collapsed")
with c_sort:
    sort_by = st.selectbox("Sort", PRODUCT_SORT_OPTIONS, label_visibility="collapsed")
with c_view:
    view_mode = st.segmented_control("View", options=["Grid", "List"], default="Grid", label_visibility="collapsed") or "Grid"

# Category Filter Chips
all_categories = ["All"] + sorted({p.category for p in products})
selected_cat = (
    st.pills("Category Filter", options=all_categories, default="All", label_visibility="collapsed")
    or "All"
)

filtered = filter_and_sort_products(
    products,
    query=query,
    category=selected_cat,
    collection=selected_col,
    status_filter=status_filter,
    sort_by=sort_by,
)

st.caption(f"Showing **{len(filtered)}** {status_filter.lower()} product(s)")

# --- Empty State or Catalogue Grid / List ---
if not filtered:
    st.markdown(
        """
        <div class="hf-panel" style="text-align:center; padding:36px 24px;">
            <div class="hf-kicker">NO MATCHING PRODUCTS</div>
            <h3 style="margin:6px 0;">Nothing matches your current filters</h3>
            <p style="color:#626B65; max-width:460px; margin:0 auto;">
                Try clearing your search query, switching between Active and Archived filters,
                or add a new verified product using <strong>+ Add Product</strong>.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
else:
    selected_id = st.session_state.get("selected_product_id")
    triggered_action: Optional[tuple[str, Product]] = None

    if view_mode == "List":
        for prod in filtered:
            act = render_product_list_row(prod, is_selected=(prod.product_id == selected_id))
            if act:
                triggered_action = (act, prod)
    else:
        cols = st.columns(3, gap="medium")
        for idx, prod in enumerate(filtered):
            with cols[idx % 3]:
                act = render_product_card(prod, is_selected=(prod.product_id == selected_id))
                if act:
                    triggered_action = (act, prod)

    if triggered_action:
        act, prod = triggered_action
        if act == "create_campaign":
            st.session_state["selected_product_id"] = prod.product_id
            st.switch_page("pages/03_campaign_studio.py")
        elif act == "view":
            _open_detail_dialog(prod, allow_mutations=allow_mutations)
        elif act == "edit":
            if allow_mutations:
                _open_edit_dialog(prod, focus_images=False)
            else:
                st.warning("Product editing is disabled in read-only mode.")
        elif act == "change_image":
            if allow_mutations:
                _open_edit_dialog(prod, focus_images=True)
            else:
                st.warning("Image modification is disabled in read-only mode.")
        elif act == "toggle_archive":
            if allow_mutations:
                new_status = "Active" if prod.status == "Archived" else "Archived"
                set_product_status(products, prod.product_id, new_status)
                st.session_state["pl_flash_success"] = f"{prod.product_name} ({prod.product_id}) marked as {new_status}."
                st.rerun()
            else:
                st.warning("Archiving is disabled in read-only mode.")
        elif act == "delete":
            if allow_mutations:
                _open_delete_dialog(prod)
            else:
                st.warning("Product deletion is disabled in read-only mode.")
