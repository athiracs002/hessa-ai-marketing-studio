"""Pydantic data model for the Brand Knowledge Base (MOD-02)."""

from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class BrandProfile(BaseModel):
    """Structured brand identity and marketing restrictions."""

    brand_name: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    industry: str = Field(default="Luxury modest fashion")
    brand_values: List[str] = Field(default_factory=list)
    brand_personality: List[str] = Field(default_factory=list)
    marketing_tone: str = Field(..., min_length=1)
    communication_style: str = Field(default="Premium editorial")
    primary_market: str = Field(default="UAE")
    secondary_market: str = Field(default="GCC")
    target_audiences: List[str] = Field(default_factory=list)
    supported_languages: List[str] = Field(default_factory=lambda: ["English", "Arabic"])
    prohibited_claims: List[str] = Field(default_factory=list)
    source_urls: List[str] = Field(default_factory=list)
    boutique_location: Optional[str] = None
    verified_services: List[str] = Field(default_factory=list)

    @field_validator("brand_name", "description", "marketing_tone")
    @classmethod
    def _strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank.")
        return cleaned
