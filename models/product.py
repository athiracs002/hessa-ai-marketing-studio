"""Pydantic data models for the Product Library (MOD-03)."""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import List, Literal, Optional
from urllib.parse import urlparse

from pydantic import BaseModel, Field, field_validator, model_validator


def _is_valid_http_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


class Product(BaseModel):
    """Verified public or curated product record without fabricated missing fields."""

    product_id: str = Field(..., min_length=1)
    product_name: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1)
    collection: Optional[str] = None
    description: str = Field(..., min_length=1)
    price: Optional[float] = Field(default=None, ge=0)
    currency: Optional[str] = "AED"
    colour: Optional[str] = None
    material: Optional[str] = None
    product_url: Optional[str] = None
    image_url: Optional[str] = None
    additional_images: List[str] = Field(default_factory=list)
    availability: Optional[str] = None
    status: Literal["Active", "Archived"] = "Active"
    verification_date: date = Field(default_factory=date.today)
    created_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("product_id", "product_name", "category", "description")
    @classmethod
    def _clean_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Required product field cannot be blank.")
        return cleaned

    @field_validator(
        "collection",
        "currency",
        "colour",
        "material",
        "product_url",
        "image_url",
        "availability",
        mode="before",
    )
    @classmethod
    def _blank_to_none(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = str(value).strip()
        return cleaned or None

    @field_validator("product_url")
    @classmethod
    def _validate_product_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        if not _is_valid_http_url(value):
            raise ValueError("product_url must be a valid HTTP/HTTPS URL.")
        return value

    @field_validator("additional_images", mode="before")
    @classmethod
    def _clean_additional_images(cls, value: Optional[List[str]]) -> List[str]:
        if not value:
            return []
        cleaned: List[str] = []
        for entry in value:
            s = str(entry).strip()
            if s and s not in cleaned:
                cleaned.append(s)
        return cleaned

    @model_validator(mode="after")
    def _validate_consistency(self) -> "Product":
        if self.price is not None and not self.currency:
            raise ValueError("Currency is required when price is provided.")
        if self.image_url and self.image_url in self.additional_images:
            self.additional_images = [
                img for img in self.additional_images if img != self.image_url
            ]
        return self

    @property
    def all_images(self) -> List[str]:
        """Return ordered list of primary + additional image references."""
        images: List[str] = []
        if self.image_url:
            images.append(self.image_url)
        for img in self.additional_images:
            if img and img not in images:
                images.append(img)
        return images


class ProductCatalog(BaseModel):
    """Wrapper for serialized product library dataset."""

    products: List[Product] = Field(default_factory=list)
