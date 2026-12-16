from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.db.base import Base
from app.models import OrderItem, Product, ProductVariant
from app.schemas.admin import MediaAsset, ProductVariantCreate
from app.schemas.products import CreateOrderRequest, ProductDetailOut


def test_variant_and_media_tables_are_registered():
    assert "product_variants" in Base.metadata.tables
    assert "variant_id" in OrderItem.__table__.columns
    assert "images" in Product.__table__.columns
    assert "brand" in Product.__table__.columns
    assert "media" in ProductVariant.__table__.columns
    unique_sku_constraints = [constraint for constraint in ProductVariant.__table__.constraints if getattr(constraint, "name", None) == "uq_product_variant_sku"]
    assert len(unique_sku_constraints) == 1
    assert [column.name for column in unique_sku_constraints[0].columns] == ["sku"]


def test_media_accepts_image_and_video_urls():
    image = MediaAsset(type="image", url="/media/product-front.webp", alt="Front view")
    video = MediaAsset(type="video", url="https://cdn.example.test/product-demo.mp4")
    assert image.type == "image"
    assert video.type == "video"


@pytest.mark.parametrize("url", ["javascript:alert(1)", "data:text/html,hello", "file:///etc/passwd"])
def test_media_rejects_non_http_or_same_origin_urls(url: str):
    with pytest.raises(ValidationError):
        MediaAsset(type="video", url=url)


def test_variant_schema_derives_hero_image_from_gallery():
    variant = ProductVariantCreate(
        sku="NH-CK-5B-SLV", title="Stainless Steel", price="13999.00", stock_qty=8,
        color_name="Stainless Steel", color_hex="#c8cdd2",
        media=[{"type": "image", "url": "/media/front.webp", "alt": "Front view"}],
        attributes={"Burners": "5", "Fuel": "LPG"},
    )
    assert variant.image_url == "/media/front.webp"
    assert variant.attributes["Burners"] == "5"


def test_variant_schema_rejects_invalid_color_and_non_positive_price():
    with pytest.raises(ValidationError):
        ProductVariantCreate(sku="NH-V-1", title="Bad", price="0", color_hex="red")


def test_checkout_line_can_reference_variant_and_preserves_product_id():
    product_id = uuid4()
    variant_id = uuid4()
    payload = CreateOrderRequest(
        items=[{"product_id": str(product_id), "variant_id": str(variant_id), "quantity": 2}],
        shipping_name="Test Customer", shipping_phone="01012345678",
        shipping_address="12 Test Street, District", shipping_city="Cairo",
    )
    assert payload.items[0].product_id == product_id
    assert payload.items[0].variant_id == variant_id
    assert payload.items[0].quantity == 2


def test_detail_response_schema_carries_gallery_and_variants():
    product_id = uuid4()
    variant_id = uuid4()
    data = {
        "id": product_id, "sku": "NH-CK-5B", "slug": "nova-cooker", "name": "Gas Cooker",
        "brand": "NOVA HOME", "category": "Cookers", "description": "Five burners",
        "price": "13999", "compare_at_price": None, "stock_qty": 9,
        "image_url": "/media/cooker.webp", "badge": "New", "featured": True,
        "images": [{"type": "image", "url": "/media/cooker.webp", "alt": "Cooker"}],
        "variants": [{
            "id": variant_id, "sku": "NH-CK-5B-LPG", "title": "LPG / Steel",
            "color_name": "Steel", "color_hex": "#c8cdd2", "price": "13999",
            "compare_at_price": None, "stock_qty": 5, "description": "LPG configuration",
            "attributes": {"Fuel": "LPG"},
            "media": [{"type": "image", "url": "/media/cooker.webp", "alt": "Cooker"}],
            "image_url": "/media/cooker.webp", "position": 0, "is_default": True,
        }],
    }
    result = ProductDetailOut.model_validate(data)
    assert len(result.images) == 1
    assert result.variants[0].id == variant_id
    assert result.variants[0].attributes["Fuel"] == "LPG"


def test_inactive_variant_cannot_be_created_as_default():
    with pytest.raises(ValidationError):
        ProductVariantCreate(
            sku="NH-V-ARCHIVED", title="Archived", price="1200.00",
            is_active=False, is_default=True,
        )


def test_variant_create_accepts_gallery_with_multiple_images_and_video():
    variant = ProductVariantCreate(
        sku="NH-V-GALLERY", title="Steel / LPG", price="13999.00", stock_qty=3,
        media=[
            {"type": "image", "url": "/media/front.webp", "sort_order": 0},
            {"type": "image", "url": "/media/side.webp", "sort_order": 1},
            {"type": "video", "url": "/media/demo.mp4", "sort_order": 2},
        ],
    )
    assert [asset.type for asset in variant.media] == ["image", "image", "video"]
    assert variant.image_url == "/media/front.webp"
