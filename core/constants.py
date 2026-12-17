"""Application-wide constants aligned with the Hessa AI Marketing Studio SRS."""

from __future__ import annotations

APP_TITLE = "Hessa AI Marketing Studio"
APP_SUBTITLE = "Luxury Modest-Fashion Marketing Workspace"

CAMPAIGN_OBJECTIVES = [
    "Product discovery",
    "Brand awareness",
    "Sales",
    "Boutique visits",
    "Collection launch",
]

CAMPAIGN_DURATIONS = [3, 7, 14]

CAMPAIGN_LANGUAGES = [
    "bilingual",
    "English",
    "Arabic",
]

CAMPAIGN_TONES = [
    "Elegant",
    "Editorial",
    "Minimal",
    "Festive",
]

CAMPAIGN_THEMES = [
    "Product launch",
    "Seasonal campaign",
    "Craftsmanship",
    "Lifestyle",
    "Custom",
]

CONTENT_FORMATS = [
    "Post",
    "Reel",
    "Story",
    "Carousel",
]

CONTENT_FORMAT_MODES = [
    "Mixed",
    "Post",
    "Reel",
    "Story",
    "Carousel",
]

CAPTION_LENGTH_OPTIONS = [
    "Short",
    "Standard",
    "Long-form",
]

REVIEW_STATUSES = [
    "draft",
    "reviewed",
    "approved",
]

PRODUCT_CATEGORIES = [
    "Abayas",
    "Kaftans",
    "Thobes & Sets",
    "Travel Wear",
    "Sheilas",
    "Dresses",
    "Other",
]

PRODUCT_CURRENCIES = [
    "AED",
    "USD",
    "SAR",
    "EUR",
    "GBP",
]

PRODUCT_AVAILABILITY_OPTIONS = [
    "",
    "In Stock",
    "Made to Order",
    "Pre-Order",
    "Boutique Exclusive",
    "Out of Stock",
]

PRODUCT_STATUSES = [
    "Active",
    "Archived",
]

PRODUCT_SORT_OPTIONS = [
    "Recently Updated",
    "Product ID (A–Z)",
    "Name (A–Z)",
    "Price (Low–High)",
    "Price (High–Low)",
]

MAX_IMAGE_FILE_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_IMAGE_EXTENSIONS = ("jpg", "jpeg", "png", "webp")

QUALITY_WEIGHTS = {
    "factual": 0.30,
    "brand": 0.25,
    "language": 0.20,
    "relevance": 0.15,
    "completeness": 0.10,
}

# Promotional / discount terms that must never appear unless explicitly verified
PROHIBITED_PROMO_TERMS = [
    "discount",
    "sale",
    "% off",
    "percent off",
    "promo code",
    "coupon",
    "flash sale",
    "clearance",
    "limited-time offer",
    "buy one get one",
    "bogo",
    "free shipping",
    "markdown",
    "خصم",
    "تخفيض",
    "تخفيضات",
    "عرض خاص",
    "كود خصم",
    "شحن مجاني",
]

UNVERIFIED_URGENCY_TERMS = [
    "only 1 left",
    "only 2 left",
    "selling out fast",
    "last chance",
    "almost gone",
    "نفذت الكمية تقريبا",
]
