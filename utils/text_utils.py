"""Text validation, Arabic detection, and CSV formula sanitization utilities."""

from __future__ import annotations

import re
from typing import Any, List, Tuple

from core.constants import PROHIBITED_PROMO_TERMS, UNVERIFIED_URGENCY_TERMS

_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")
_ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
_PRICE_CANDIDATE_RE = re.compile(
    r"(?:(?:AED|USD|SAR|EUR|GBP|د\.إ|درهم(?:\s+إماراتي)?)\s*[:\-]?\s*([0-9][0-9,]*(?:\.[0-9]+)?)|"
    r"([0-9][0-9,]*(?:\.[0-9]+)?)\s*(?:AED|USD|SAR|EUR|GBP|د\.إ|درهم(?:\s+إماراتي)?))",
    re.IGNORECASE,
)


def sanitize_csv_cell(value: Any) -> str:
    """Neutralize spreadsheet formula injection in exported CSV cells (NFR-015)."""
    if value is None:
        return ""
    text = str(value)
    stripped = text.lstrip(" ")
    if stripped.startswith(_FORMULA_PREFIXES) or text.startswith(_FORMULA_PREFIXES):
        return f"'{text}"
    return text


def contains_arabic(text: Optional[str]) -> bool:
    """Return True if text contains Arabic script characters."""
    if not text:
        return False
    return bool(_ARABIC_CHAR_RE.search(text))


def extract_mentioned_prices(text: str) -> List[Tuple[float, str]]:
    """Extract numeric prices paired with currency indicators from marketing text."""
    if not text:
        return []
    results: List[Tuple[float, str]] = []
    for match in _PRICE_CANDIDATE_RE.finditer(text):
        raw_num = match.group(1) or match.group(2)
        if not raw_num:
            continue
        try:
            numeric = float(raw_num.replace(",", ""))
        except ValueError:
            continue
        snippet = match.group(0).upper()
        currency = "AED" if ("AED" in snippet or "د.إ" in snippet or "درهم" in snippet) else snippet
        results.append((numeric, currency))
    return results


def find_prohibited_promo_claims(text: str) -> List[str]:
    """Identify unverified discount or promotional keywords in generated copy."""
    if not text:
        return []
    lowered = text.lower()
    found: List[str] = []
    for term in PROHIBITED_PROMO_TERMS:
        if term in lowered:
            found.append(term)
    if re.search(r"\b\d{1,3}\s*%", lowered):
        found.append("percentage discount/offer (%)")
    return sorted(set(found))


def find_unverified_urgency_claims(text: str) -> List[str]:
    """Identify unsupported scarcity or urgency statements."""
    if not text:
        return []
    lowered = text.lower()
    return sorted({term for term in UNVERIFIED_URGENCY_TERMS if term in lowered})
