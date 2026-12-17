"""Environment and runtime configuration loader."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ASSETS_DIR = BASE_DIR / "assets"
PRODUCT_IMAGES_DIR = DATA_DIR / "product_images"

load_dotenv(BASE_DIR / ".env")


def _read_secret_or_env(key: str, default: str = "") -> str:
    """Read configuration from environment variables or Streamlit secrets."""
    value = os.getenv(key)
    if value:
        return value.strip()
    try:
        import streamlit as st

        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        pass
    return default


@dataclass(frozen=True)
class AppConfig:
    """Immutable runtime settings for the application."""

    gemini_api_key: str
    gemini_model: str
    request_timeout_seconds: int
    generation_temperature: float
    evaluation_temperature: float
    max_retries: int
    products_path: Path
    brand_profile_path: Path
    sample_campaign_path: Path
    product_images_dir: Path = PRODUCT_IMAGES_DIR
    allow_product_mutations: bool = True


def get_config() -> AppConfig:
    """Build current runtime configuration without exposing secrets."""
    timeout_raw = _read_secret_or_env("GEMINI_TIMEOUT_SECONDS", "90")
    try:
        timeout = max(10, int(timeout_raw))
    except ValueError:
        timeout = 90

    allow_mut_raw = _read_secret_or_env("ALLOW_PRODUCT_MUTATIONS", "true").lower()
    allow_mutations = allow_mut_raw not in {"false", "0", "no", "off"}

    return AppConfig(
        gemini_api_key=_read_secret_or_env("GEMINI_API_KEY", ""),
        gemini_model=_read_secret_or_env("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        request_timeout_seconds=timeout,
        generation_temperature=0.7,
        evaluation_temperature=0.1,
        max_retries=2,
        products_path=DATA_DIR / "products.json",
        product_images_dir=PRODUCT_IMAGES_DIR,
        brand_profile_path=DATA_DIR / "brand_profile.json",
        sample_campaign_path=DATA_DIR / "sample_campaign.json",
        allow_product_mutations=allow_mutations,
    )
