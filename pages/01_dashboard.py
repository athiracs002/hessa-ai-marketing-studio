"""UI-01: Porcelain & Emerald HESSA AI Marketing Overview Dashboard (MOD-01)."""

from __future__ import annotations

from datetime import date, timedelta
import html
import streamlit as st

from components.navigation import get_hero_image_data_uri, render_status_badge
from core.session_manager import (
    get_active_campaign,
    get_active_products,
    get_campaigns,
    load_demo_campaign_into_session,
)


def _compute_productivity_snapshot(campaigns: list) -> tuple[float, float]:
    """Return (time_reduction_pct, total_hours_saved) strictly from session data."""
    if not campaigns:
        return 0.0, 0.0
    defaults = st.session_state.get(
        "productivity_inputs",
        {"manual_prep_minutes": 120.0, "human_review_minutes": 20.0, "campaigns_per_month": 4},
    )
    manual_min = float(defaults.get("manual_prep_minutes", 120.0))
    review_min = float(defaults.get("human_review_minutes", 20.0))

    total_saved_min = 0.0
    for camp in campaigns:
        ai_min = camp.generation_time / 60.0
        total_saved_min += max(0.0, manual_min - (ai_min + review_min))

    avg_saved = total_saved_min / len(campaigns)
    pct_saved = (avg_saved / manual_min) * 100.0 if manual_min > 0 else 0.0
    return pct_saved, total_saved_min / 60.0


def _build_donut_svg(counts: dict[str, int], total: int) -> str:
    """Build multi-segment SVG donut chart using emerald, sage, and champagne tokens."""
    palette = {
        "Reel": "#164B3B",
        "Post": "#B8CBBF",
        "Carousel": "#C5B69F",
        "Story": "#E1E6E0",
    }
    radius = 42
    circumference = 2 * 3.14159265 * radius
    if total <= 0:
        segments_svg = (
            f'<circle cx="56" cy="56" r="{radius}" fill="none" stroke="#E1E6E0" stroke-width="13"/>'
        )
    else:
        offset = 0.0
        parts = []
        for fmt in ("Reel", "Post", "Carousel", "Story"):
            cnt = counts.get(fmt, 0)
            if cnt <= 0:
                continue
            seg_len = (cnt / total) * circumference
            gap = min(2.0, seg_len * 0.14)
            dash = max(0.5, seg_len - gap)
            parts.append(
                f'<circle cx="56" cy="56" r="{radius}" fill="none" '
                f'stroke="{palette[fmt]}" stroke-width="13" '
                f'stroke-dasharray="{dash:.2f} {circumference:.2f}" '
                f'stroke-dashoffset="{-offset:.2f}" transform="rotate(-90 56 56)"/>'
            )
            offset += seg_len
        segments_svg = "".join(parts)

    return f"""
    <svg width="112" height="112" viewBox="0 0 112 112" aria-label="Content distribution">
        {segments_svg}
        <text x="56" y="54" text-anchor="middle" font-family="Playfair Display, Georgia, serif"
              font-size="24" font-weight="700" fill="#142D26">{total}</text>
        <text x="56" y="69" text-anchor="middle" font-family="Inter, sans-serif"
              font-size="8.5" font-weight="600" letter-spacing="1.2" fill="#8A918C">ITEMS</text>
    </svg>
    """


def _build_productivity_ring_svg(pct: float) -> str:
    """Build emerald donut ring for Marketing Productivity card."""
    radius = 34
    circumference = 2 * 3.14159265 * radius
    clamped = max(0.0, min(100.0, pct))
    dash = (clamped / 100.0) * circumference
    return f"""
    <svg width="92" height="92" viewBox="0 0 92 92" aria-label="Productivity ring">
        <circle cx="46" cy="46" r="{radius}" fill="none" stroke="#E1E6E0" stroke-width="10"/>
        <circle cx="46" cy="46" r="{radius}" fill="none" stroke="#164B3B" stroke-width="10"
                stroke-linecap="round"
                stroke-dasharray="{dash:.2f} {circumference:.2f}"
                transform="rotate(-90 46 46)"/>
    </svg>
    """


# --- Top Header Bar ---
products = get_active_products()
campaigns = get_campaigns()
active_camp = get_active_campaign()
hero_uri = get_hero_image_data_uri()

top_left, top_search, top_avatar = st.columns([1.85, 1.1, 0.38])
with top_left:
    st.title("Good morning, Athira.")
    st.caption("Create with purpose. Market with intelligence.")
with top_search:
    search_query = st.text_input(
        "Search",
        placeholder="Search campaigns, products, content...",
        label_visibility="collapsed",
    )
with top_avatar:
    st.markdown(
        """
        <div class="hf-top-actions">
            <span class="hf-icon-circle" title="Workspace Alerts">◷</span>
            <span class="hf-avatar-circle" title="Hessa Falasi Studio">AF</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

if search_query.strip():
    q = search_query.strip().lower()
    matched_products = [p for p in products if q in p.product_name.lower() or q in p.category.lower() or q in p.product_id.lower()]
    matched_campaigns = [c for c in campaigns if q in c.campaign_name.lower() or q in c.product_name.lower()]
    st.info(
        f"Search results for **{search_query}**: {len(matched_products)} product(s), {len(matched_campaigns)} campaign(s)."
    )
    if matched_products:
        st.caption("Matching products: " + ", ".join(f"{p.product_name} ({p.product_id})" for p in matched_products[:4]))

# --- Asymmetric Bento Grid ---
main_col, rail_col = st.columns([1.9, 1.0], gap="large")

with main_col:
    hero_img_html = (
        f'<img src="{hero_uri}" alt="Hessa Falasi Luxury Modest Fashion Editorial"/>'
        if hero_uri
        else ""
    )
    st.markdown(
        f"""
        <div class="hf-hero-banner">
            <div class="hf-hero-content">
                <div class="hf-hero-kicker">AI CAMPAIGN STUDIO</div>
                <div class="hf-hero-title">From collection<br/>to campaign.</div>
                <div class="hf-hero-sub">Turn your products into thoughtful marketing experiences.</div>
                <div class="hf-hero-dots">
                    <span class="hf-hero-dot active"></span>
                    <span class="hf-hero-dot"></span>
                    <span class="hf-hero-dot"></span>
                </div>
            </div>
            <div class="hf-hero-visual">{hero_img_html}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cta1, cta2, cta3 = st.columns([1.25, 1.35, 1.4])
    with cta1:
        if st.button("Create a campaign  →", type="primary", use_container_width=True):
            st.switch_page("pages/03_campaign_studio.py")
    with cta2:
        if st.button("Load Demo Campaign", use_container_width=True):
            demo = load_demo_campaign_into_session()
            st.success(f"Loaded demo: {demo.campaign_name}")
            st.rerun()
    with cta3:
        if st.button(f"Browse {len(products)} Products", use_container_width=True):
            st.switch_page("pages/02_product_library.py")

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    # 4 KPI Cards (Strictly real session counts)
    total_items = sum(len(c.content_items) for c in campaigns)
    approved_items = sum(
        1 for c in campaigns for item in c.content_items if item.review_status == "approved"
    )
    pct_saved, hours_saved = _compute_productivity_snapshot(campaigns)

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.markdown(
            f"""
            <div class="hf-kpi-card">
                <div class="hf-kpi-icon">◫</div>
                <div class="hf-kpi-value">{len(campaigns):02d}</div>
                <div class="hf-kpi-footer">
                    <span class="hf-kpi-label">Campaigns</span>
                    <span class="hf-kpi-delta">{len(products)} SKUs</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f"""
            <div class="hf-kpi-card">
                <div class="hf-kpi-icon">▤</div>
                <div class="hf-kpi-value">{total_items:02d}</div>
                <div class="hf-kpi-footer">
                    <span class="hf-kpi-label">Content items</span>
                    <span class="hf-kpi-delta">Session</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k3:
        approval_pct = int(round((approved_items / total_items) * 100)) if total_items else 0
        st.markdown(
            f"""
            <div class="hf-kpi-card">
                <div class="hf-kpi-icon">✓</div>
                <div class="hf-kpi-value">{approved_items:02d}</div>
                <div class="hf-kpi-footer">
                    <span class="hf-kpi-label">Approved</span>
                    <span class="hf-kpi-delta">{approval_pct}%</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k4:
        st.markdown(
            f"""
            <div class="hf-kpi-card">
                <div class="hf-kpi-icon">◷</div>
                <div class="hf-kpi-value">{hours_saved:.1f}h</div>
                <div class="hf-kpi-footer">
                    <span class="hf-kpi-label">Time saved</span>
                    <span class="hf-kpi-delta">{pct_saved:.0f}%</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    # Quick Actions + Marketing Productivity
    qa_col, prod_col = st.columns([1.48, 1.0], gap="medium")
    with qa_col:
        st.markdown(
            """
            <div class="hf-panel" style="margin-bottom:8px;">
                <div class="hf-panel-header" style="margin-bottom:12px;">
                    <div class="hf-panel-title">Quick actions</div>
                </div>
                <div class="hf-quick-grid">
                    <div class="hf-quick-tile hf-quick-tile-featured">
                        <div style="color:#164B3B; font-size:15px;">✦</div>
                        <div class="hf-quick-title">Create campaign</div>
                        <div class="hf-quick-desc">Build a full marketing plan with AI.</div>
                    </div>
                    <div class="hf-quick-tile">
                        <div style="color:#164B3B; font-size:15px;">✎</div>
                        <div class="hf-quick-title">Write content</div>
                        <div class="hf-quick-desc">Generate captions, copy and CTAs.</div>
                    </div>
                    <div class="hf-quick-tile">
                        <div style="color:#164B3B; font-size:15px;">▦</div>
                        <div class="hf-quick-title">Plan calendar</div>
                        <div class="hf-quick-desc">Schedule and organise your content.</div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        qb1, qb2, qb3 = st.columns(3)
        with qb1:
            if st.button("Campaign Studio", key="qa_camp", use_container_width=True):
                st.switch_page("pages/03_campaign_studio.py")
        with qb2:
            if st.button("Content Studio", key="qa_cont", use_container_width=True):
                st.switch_page("pages/04_content_studio.py")
        with qb3:
            if st.button("Content Calendar", key="qa_cal", use_container_width=True):
                st.switch_page("pages/06_content_calendar.py")

    with prod_col:
        ring_svg = _build_productivity_ring_svg(pct_saved)
        st.markdown(
            f"""
            <div class="hf-panel" style="min-height:178px; display:flex; flex-direction:column; justify-content:space-between;">
                <div class="hf-panel-title">Marketing productivity</div>
                <div style="display:flex; align-items:center; justify-content:space-between; gap:12px; margin-top:8px;">
                    <div>
                        <div style="font-family:'Playfair Display', Georgia, serif; font-size:34px; font-weight:700; line-height:1; color:#142D26;">
                            {pct_saved:.0f}%
                        </div>
                        <div style="font-size:13px; color:#626B65; margin-top:4px;">Time reduction</div>
                    </div>
                    <div>{ring_svg}</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Recent Campaigns Panel
    rc_head_l, rc_head_r = st.columns([3, 1])
    with rc_head_l:
        st.markdown('<div class="hf-panel-title" style="margin:8px 0;">Recent campaigns</div>', unsafe_allow_html=True)
    with rc_head_r:
        if st.button("View all  →", key="rc_view_all", use_container_width=True):
            st.switch_page("pages/06_content_calendar.py")

    if not campaigns:
        st.markdown(
            """
            <div class="hf-panel">
                <div style="font-size:13.5px; color:#626B65;">
                    No campaigns generated in this session yet. Click <strong>Create a campaign →</strong> above
                    to run Gemini AI, or click <strong>Load Demo Campaign</strong> to explore the sample dataset.
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    else:
        for camp in campaigns[:4]:
            badge_html = render_status_badge(camp.status)
            thumb_html = (
                f'<img class="hf-swatch" src="{hero_uri}" alt="Campaign swatch"/>'
                if hero_uri
                else '<div class="hf-swatch"></div>'
            )
            st.markdown(
                f"""
                <div class="hf-recent-row">
                    <div style="display:flex; align-items:center; gap:12px;">
                        {thumb_html}
                        <div>
                            <div style="font-weight:600; font-size:14px; color:#142D26;">{html.escape(camp.campaign_name)}</div>
                            <div style="font-size:12.5px; color:#626B65;">
                                {camp.duration} days · {html.escape(camp.objective)} · {camp.generation_time:.1f}s
                            </div>
                        </div>
                    </div>
                    <div>{badge_html}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

with rail_col:
    # 1. Content Calendar Right-Rail Widget
    start_ref = st.session_state.get("campaign_start_date", date.today())
    month_label = start_ref.strftime("%B %Y")
    week_days = [start_ref + timedelta(days=i) for i in range(7)]
    active_day_idx = 0

    day_cells_html = []
    for idx, d in enumerate(week_days):
        cls = "hf-cal-day hf-cal-day-active" if idx == active_day_idx else "hf-cal-day"
        day_cells_html.append(
            f'<div class="{cls}"><div>{d.strftime("%a")}</div>'
            f'<div class="hf-cal-day-num">{d.day}</div>'
            f'<div class="hf-cal-day-dot"></div></div>'
        )

    featured_title = "No scheduled deliverable yet"
    featured_sub = "Generate or load a campaign"
    featured_date_label = start_ref.strftime("%a, %b %d")
    if active_camp and active_camp.content_items:
        first_item = active_camp.content_items[0]
        featured_title = first_item.content_title
        featured_sub = f"{first_item.content_format} · {active_camp.campaign_name}"
        if first_item.publishing_date:
            featured_date_label = first_item.publishing_date.strftime("%a, %b %d")

    thumb_cal = (
        f'<img class="hf-swatch" style="width:48px; height:48px;" src="{hero_uri}" alt="Scheduled look"/>'
        if hero_uri
        else '<div class="hf-swatch" style="width:48px; height:48px;"></div>'
    )

    st.markdown(
        f"""
        <div class="hf-panel">
            <div class="hf-panel-header">
                <div class="hf-panel-title">Content calendar</div>
                <span class="hf-panel-link">{html.escape(month_label)}</span>
            </div>
            <div class="hf-cal-strip">
                <div class="hf-cal-month">
                    <span>‹</span><span>{html.escape(month_label)}</span><span>›</span>
                </div>
                <div class="hf-cal-grid">
                    {''.join(day_cells_html)}
                </div>
            </div>
            <div class="hf-cal-featured">
                {thumb_cal}
                <div style="min-width:0;">
                    <div style="font-size:12px; color:#626B65;">{html.escape(featured_date_label)}</div>
                    <div style="font-family:'Playfair Display', Georgia, serif; font-size:16px; font-weight:600; color:#142D26;">
                        {html.escape(featured_title)}
                    </div>
                    <div style="font-size:12.5px; color:#626B65; white-space:nowrap; overflow:hidden; text-overflow:ellipsis;">
                        {html.escape(featured_sub)}
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("View full calendar  →", key="rail_view_cal", use_container_width=True):
        st.switch_page("pages/06_content_calendar.py")

    st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

    # 2. Content Distribution Donut Widget
    all_items = [item for c in campaigns for item in c.content_items]
    format_counts = {
        "Reel": sum(1 for i in all_items if i.content_format == "Reel"),
        "Post": sum(1 for i in all_items if i.content_format == "Post"),
        "Carousel": sum(1 for i in all_items if i.content_format == "Carousel"),
        "Story": sum(1 for i in all_items if i.content_format == "Story"),
    }
    dist_total = len(all_items)
    donut_svg = _build_donut_svg(format_counts, dist_total)

    def _pct_str(fmt: str) -> str:
        if dist_total == 0:
            return "0%"
        return f"{round((format_counts[fmt] / dist_total) * 100)}%"

    st.markdown(
        f"""
        <div class="hf-panel">
            <div class="hf-panel-title" style="margin-bottom:12px;">Content distribution</div>
            <div style="display:flex; align-items:center; gap:16px;">
                <div style="flex-shrink:0;">{donut_svg}</div>
                <div style="flex:1; font-size:13px; line-height:1.95;">
                    <div style="display:flex; justify-content:space-between;">
                        <span><span class="hf-status-dot" style="background:#164B3B;"></span>Reels</span>
                        <strong>{_pct_str("Reel")}</strong>
                    </div>
                    <div style="display:flex; justify-content:space-between;">
                        <span><span class="hf-status-dot" style="background:#B8CBBF;"></span>Posts</span>
                        <strong>{_pct_str("Post")}</strong>
                    </div>
                    <div style="display:flex; justify-content:space-between;">
                        <span><span class="hf-status-dot" style="background:#C5B69F;"></span>Carousels</span>
                        <strong>{_pct_str("Carousel")}</strong>
                    </div>
                    <div style="display:flex; justify-content:space-between;">
                        <span><span class="hf-status-dot" style="background:#E1E6E0;"></span>Stories</span>
                        <strong>{_pct_str("Story")}</strong>
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # 3. AI Insight Card
    insight_msg = (
        f"Content creation is {pct_saved:.0f}% faster than manual workflows across your {len(campaigns)} session campaign(s)."
        if campaigns
        else f"Ready to generate grounded bilingual campaigns across {len(products)} verified Hessa Falasi products."
    )
    st.markdown(
        f"""
        <div class="hf-insight-card">
            <div class="hf-insight-title">✦ AI insight</div>
            <div class="hf-insight-body">{html.escape(insight_msg)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
