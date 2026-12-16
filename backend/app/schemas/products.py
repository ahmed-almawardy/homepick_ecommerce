from decimal import Decimal
from typing import Any, Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class RatingSummary(BaseModel):
    rating_count: int = 0
    rating_average: float | None = None


class ProductOut(RatingSummary):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    sku: str
    slug: str
    name: str
    brand: str | None = None
    category: str
    description: str
    price: Decimal
    compare_at_price: Decimal | None
    stock_qty: int
    image_url: str
    badge: str | None
    featured: bool
    has_variants: bool = False


class ProductMediaOut(BaseModel):
    type: Literal["image", "video"]
    url: str
    alt: str = ""
    sort_order: int = 0


class ProductVariantOut(RatingSummary):
    id: UUID
    sku: str
    title: str
    color_name: str | None = None
    color_hex: str | None = None
    price: Decimal
    compare_at_price: Decimal | None = None
    stock_qty: int
    description: str = ""
    attributes: dict[str, Any] = Field(default_factory=dict)
    media: list[ProductMediaOut] = Field(default_factory=list)
    image_url: str = ""
    position: int = 0
    is_default: bool = False


class ProductDetailOut(ProductOut):
    brand: str | None = None
    images: list[ProductMediaOut] = Field(default_factory=list)
    variants: list[ProductVariantOut] = Field(default_factory=list)


class ProductPage(BaseModel):
    items: list[ProductOut]
    total: int
    page: int
    page_size: int


class OrderLineIn(BaseModel):
    product_id: UUID
    variant_id: UUID | None = None
    quantity: int = Field(ge=1, le=20)


class CreateOrderRequest(BaseModel):
    items: list[OrderLineIn] = Field(min_length=1, max_length=30)
    shipping_name: str = Field(min_length=2, max_length=160)
    shipping_phone: str = Field(min_length=8, max_length=32)
    shipping_address: str = Field(min_length=8, max_length=1000)
    shipping_city: str = Field(min_length=2, max_length=100)


class OrderOut(BaseModel):
    id: str
    order_number: str
    status: str
    payment_status: str
    subtotal: Decimal
    shipping_fee: Decimal
    total: Decimal
    currency: str
    created_at: str
