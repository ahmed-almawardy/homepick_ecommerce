from __future__ import annotations

from datetime import date, datetime, time, timedelta, UTC
from zoneinfo import ZoneInfo
from typing import Literal
from decimal import Decimal

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator, model_validator


def utc_bounds(start: date, end: date) -> tuple[datetime, datetime]:
    if end < start:
        raise HTTPException(status_code=422, detail="The end date must be on or after the start date")
    if (end - start).days > 366:
        raise HTTPException(status_code=422, detail="Analytics date range cannot exceed 367 days")
    # Store reporting dates follow the storefront's Egyptian local calendar.
    # Convert local midnight boundaries to UTC for timestamptz comparisons.
    cairo = ZoneInfo("Africa/Cairo")
    start_local = datetime.combine(start, time.min, tzinfo=cairo)
    end_local = datetime.combine(end + timedelta(days=1), time.min, tzinfo=cairo)
    return start_local.astimezone(UTC), end_local.astimezone(UTC)


class MediaAsset(BaseModel):
    type: Literal["image", "video"] = "image"
    url: str = Field(min_length=1, max_length=700)
    alt: str = Field(default="", max_length=240)
    sort_order: int = Field(default=0, ge=0, le=1000)

    @field_validator("url")
    @classmethod
    def safe_media_url(cls, value: str) -> str:
        if not (value.startswith("/") or value.startswith("https://") or value.startswith("http://")):
            raise ValueError("Media URL must be a same-origin path or HTTP(S) URL")
        return value


class ProductVariantCreate(BaseModel):
    sku: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=1, max_length=180)
    color_name: str | None = Field(default=None, max_length=80)
    color_hex: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    compare_at_price: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    stock_qty: int = Field(default=0, ge=0, le=1000000)
    description: str = Field(default="", max_length=10000)
    attributes: dict[str, str] = Field(default_factory=dict, max_length=30)
    media: list[MediaAsset] = Field(default_factory=list, max_length=20)
    image_url: str = Field(default="", max_length=700)
    position: int = Field(default=0, ge=0, le=10000)
    is_default: bool = False
    is_active: bool = True

    @model_validator(mode="after")
    def compare_price_is_higher(self):
        if self.compare_at_price is not None and self.compare_at_price <= self.price:
            raise ValueError("Compare-at price must be greater than the selling price")
        if self.is_default and not self.is_active:
            raise ValueError("An inactive variant cannot be the default selection")
        if not self.image_url:
            first_image = next((media.url for media in self.media if media.type == "image"), "")
            self.image_url = first_image
        return self


class ProductVariantUpdate(BaseModel):
    sku: str | None = Field(default=None, min_length=2, max_length=80)
    title: str | None = Field(default=None, min_length=1, max_length=180)
    color_name: str | None = Field(default=None, max_length=80)
    color_hex: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    price: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    compare_at_price: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    stock_qty: int | None = Field(default=None, ge=0, le=1000000)
    description: str | None = Field(default=None, max_length=10000)
    attributes: dict[str, str] | None = Field(default=None, max_length=30)
    media: list[MediaAsset] | None = Field(default=None, max_length=20)
    image_url: str | None = Field(default=None, max_length=700)
    position: int | None = Field(default=None, ge=0, le=10000)
    is_default: bool | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def compare_price_is_higher(self):
        if self.price is not None and self.compare_at_price is not None and self.compare_at_price <= self.price:
            raise ValueError("Compare-at price must be greater than the selling price")
        return self


class ProductCreate(BaseModel):
    sku: str = Field(min_length=2, max_length=80)
    slug: str = Field(min_length=2, max_length=180, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    name: str = Field(min_length=2, max_length=220)
    brand: str | None = Field(default=None, max_length=120)
    category: str = Field(min_length=2, max_length=100)
    description: str = Field(default="", max_length=10000)
    price: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    compare_at_price: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    stock_qty: int = Field(default=0, ge=0, le=1000000)
    image_url: str = Field(min_length=1, max_length=700)
    images: list[MediaAsset] = Field(default_factory=list, max_length=30)
    badge: str | None = Field(default=None, max_length=50)
    featured: bool = False
    is_active: bool = True


class ProductUpdate(BaseModel):
    sku: str | None = Field(default=None, min_length=2, max_length=80)
    slug: str | None = Field(default=None, min_length=2, max_length=180, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    name: str | None = Field(default=None, min_length=2, max_length=220)
    brand: str | None = Field(default=None, max_length=120)
    category: str | None = Field(default=None, min_length=2, max_length=100)
    description: str | None = Field(default=None, max_length=10000)
    price: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    compare_at_price: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    stock_qty: int | None = Field(default=None, ge=0, le=1000000)
    image_url: str | None = Field(default=None, min_length=1, max_length=700)
    images: list[MediaAsset] | None = Field(default=None, max_length=30)
    badge: str | None = Field(default=None, max_length=50)
    featured: bool | None = None
    is_active: bool | None = None


class OfferCreate(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    subtitle: str = Field(default="", max_length=300)
    title_ar: str | None = Field(default=None, max_length=180)
    subtitle_ar: str | None = Field(default=None, max_length=300)
    image_url: str = Field(min_length=1, max_length=700)
    link_url: str = Field(default="/en/products", max_length=700)
    badge: str | None = Field(default=None, max_length=60)
    is_active: bool = True
    sort_order: int = Field(default=0, ge=0, le=10000)
    starts_at: datetime | None = None
    ends_at: datetime | None = None

    @model_validator(mode="after")
    def dates_are_ordered(self):
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValueError("Offer end time must be later than its start time")
        return self


class OfferUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=180)
    subtitle: str | None = Field(default=None, max_length=300)
    title_ar: str | None = Field(default=None, max_length=180)
    subtitle_ar: str | None = Field(default=None, max_length=300)
    image_url: str | None = Field(default=None, min_length=1, max_length=700)
    link_url: str | None = Field(default=None, max_length=700)
    badge: str | None = Field(default=None, max_length=60)
    is_active: bool | None = None
    sort_order: int | None = Field(default=None, ge=0, le=10000)
    starts_at: datetime | None = None
    ends_at: datetime | None = None

    @model_validator(mode="after")
    def dates_are_ordered(self):
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValueError("Offer end time must be later than its start time")
        return self

