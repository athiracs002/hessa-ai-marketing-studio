"""UI-09: Brand Knowledge Base Settings (MOD-02)."""

from __future__ import annotations

import streamlit as st

from core.config import get_config
from core.session_manager import get_brand_profile, set_brand_profile
from models.brand import BrandProfile
from utils.file_handler import load_brand_profile, save_brand_profile

st.markdown('<div class="hf-kicker">BRAND KNOWLEDGE BASE</div>', unsafe_allow_html=True)
st.title("Brand Settings")
st.caption("Configure Hessa Falasi's public brand identity, tone of voice, prohibited claims, and source URLs injected into AI prompts.")

profile = get_brand_profile()

with st.form("brand_settings_form"):
    st.markdown('<div class="hf-section-label" style="margin-top:0;">1. Brand Identity & Positioning</div>', unsafe_allow_html=True)
    c1, c2 = st.columns(2)
    with c1:
        brand_name = st.text_input("Brand Name*", value=profile.brand_name)
        industry = st.text_input("Industry", value=profile.industry)
        marketing_tone = st.text_input("Marketing Tone*", value=profile.marketing_tone)
        communication_style = st.text_input("Communication Style", value=profile.communication_style)
    with c2:
        primary_market = st.text_input("Primary Market", value=profile.primary_market)
        secondary_market = st.text_input("Secondary Market", value=profile.secondary_market)
        boutique_location = st.text_input("Boutique Location", value=profile.boutique_location or "")
        supported_languages = st.text_input(
            "Supported Languages (comma-separated)",
            value=", ".join(profile.supported_languages),
        )

    description = st.text_area("Brand Description*", value=profile.description, height=90)

    st.markdown('<div class="hf-section-label">2. Brand Values & Audiences</div>', unsafe_allow_html=True)
    v1, v2 = st.columns(2)
    with v1:
        brand_values = st.text_area("Brand Values (one per line)", value="\n".join(profile.brand_values), height=100)
    with v2:
        target_audiences = st.text_area("Target Audiences (one per line)", value="\n".join(profile.target_audiences), height=100)
    brand_personality = st.text_input("Brand Personality (comma-separated)", value=", ".join(profile.brand_personality))

    st.markdown('<div class="hf-section-label">3. Compliance & Public Sources</div>', unsafe_allow_html=True)
    g1, g2 = st.columns(2)
    with g1:
        prohibited_claims = st.text_area(
            "Prohibited Marketing Claims (one per line)",
            value="\n".join(profile.prohibited_claims),
            height=100,
        )
    with g2:
        source_urls = st.text_area(
            "Public Brand Source URLs (one per line)",
            value="\n".join(profile.source_urls),
            height=100,
        )

    save_clicked = st.form_submit_button("Save Brand Guidelines", type="primary")

if save_clicked:
    try:
        updated = BrandProfile(
            brand_name=brand_name,
            description=description,
            industry=industry,
            brand_values=[line.strip() for line in brand_values.splitlines() if line.strip()],
            brand_personality=[x.strip() for x in brand_personality.split(",") if x.strip()],
            marketing_tone=marketing_tone,
            communication_style=communication_style,
            primary_market=primary_market,
            secondary_market=secondary_market,
            target_audiences=[line.strip() for line in target_audiences.splitlines() if line.strip()],
            supported_languages=[x.strip() for x in supported_languages.split(",") if x.strip()],
            prohibited_claims=[line.strip() for line in prohibited_claims.splitlines() if line.strip()],
            source_urls=[line.strip() for line in source_urls.splitlines() if line.strip()],
            boutique_location=boutique_location.strip() or None,
            verified_services=profile.verified_services,
        )
        set_brand_profile(updated)
        save_brand_profile(get_config().brand_profile_path, updated)
        st.success("Brand guidelines updated and persisted to data/brand_profile.json.")
    except Exception as exc:
        st.error(f"Could not save brand settings: {exc}")

if st.button("Reload Brand Profile from Disk"):
    reloaded = load_brand_profile(get_config().brand_profile_path)
    set_brand_profile(reloaded)
    st.success("Reloaded brand profile from disk.")
    st.rerun()
