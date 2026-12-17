"""Hessa AI Marketing Studio — Streamlit Application Entry Point."""

from __future__ import annotations

import streamlit as st

from components.navigation import apply_luxury_theme, render_sidebar_context
from core.constants import APP_TITLE
from core.session_manager import init_session_state

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="H",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_session_state()
apply_luxury_theme()
render_sidebar_context()

pages = [
    st.Page("pages/01_dashboard.py", title="Overview", icon=":material/home:", default=True),
    st.Page("pages/02_product_library.py", title="Product Library", icon=":material/shopping_bag:"),
    st.Page("pages/03_campaign_studio.py", title="Campaign Studio", icon=":material/auto_awesome:"),
    st.Page("pages/04_content_studio.py", title="Content Studio", icon=":material/chat_bubble_outline:"),
    st.Page("pages/05_creative_studio.py", title="Creative Studio", icon=":material/movie_creation:"),
    st.Page("pages/06_content_calendar.py", title="Content Calendar", icon=":material/calendar_today:"),
    st.Page("pages/07_brand_review.py", title="Brand Review", icon=":material/verified_user:"),
    st.Page("pages/08_productivity.py", title="Productivity", icon=":material/bar_chart:"),
    st.Page("pages/09_brand_settings.py", title="Brand Settings", icon=":material/settings:"),
]

nav = st.navigation(pages)
nav.run()
