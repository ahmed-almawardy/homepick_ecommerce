import asyncio
import json
from decimal import Decimal
from pathlib import Path

from redis.asyncio import from_url
from sqlalchemy import select

from app.core.config import get_settings
from app.services.catalog_cache import invalidate_catalog_cache

from app.db.session import AsyncSessionLocal
from app.models import Offer, Product, ProductVariant

PRODUCTS = json.loads(Path(__file__).with_name("catalog.json").read_text(encoding="utf-8"))


def seed_variants(data):
    for raw in data:
        values = dict(raw)
        for key in ("price", "compare_at_price"):
            if values[key] is not None:
                values[key] = Decimal(values[key])
        yield ProductVariant(**values)


async def main():
    async with AsyncSessionLocal() as db:
        for item in PRODUCTS:
            existing = await db.scalar(select(Product).where(Product.sku == item["sku"]))
            values = dict(item)
            variants = values.pop("variants")
            values.pop("kind")
            values.pop("specifications")
            values.setdefault("brand", "Homepick")
            values["images"] = [
                {
                    "type": "image",
                    "url": values["image_url"],
                    "alt": values["name"],
                    "sort_order": 0,
                }
            ]
            values["price"] = Decimal(values["price"])
            values["compare_at_price"] = (
                Decimal(values["compare_at_price"]) if values["compare_at_price"] else None
            )
            if existing:
                # Repair the former placeholder SVG asset paths while preserving
                # any administrator-uploaded/custom image URLs.
                current_image = (existing.image_url or "").lower()
                old_demo = {
                    "NH-WH-50": "/images/products/air-conditioner.webp",
                    "NH-AF-6L": "/images/products/blender.webp",
                }.get(item["sku"])
                if old_demo and current_image == old_demo:
                    existing.image_url = values["image_url"]
                    existing.images = [
                        dict(asset, url=values["image_url"])
                        if asset.get("url") == old_demo
                        else asset
                        for asset in existing.images or []
                    ]
                if not current_image or (
                    current_image.startswith("/images/products/") and current_image.endswith(".svg")
                ):
                    existing.image_url = values["image_url"]
                if not existing.images:
                    existing.images = values["images"]
                if not existing.brand:
                    existing.brand = values["brand"]
                if (
                    existing.sku == "NH-CK-5B"
                    and existing.price == values["price"]
                    and existing.stock_qty == values["stock_qty"]
                    and not await db.scalar(
                        select(ProductVariant.id).where(ProductVariant.product_id == existing.id)
                    )
                ):
                    for variant in seed_variants(variants):
                        variant.product_id = existing.id
                        db.add(variant)
                continue
            db.add(Product(**values, variants=list(seed_variants(variants))))

        offers = [
            {
                "title": "A little more for your home",
                "subtitle": "Discover useful appliances and everyday value.",
                "title_ar": "المزيد من الراحة لمنزلك",
                "subtitle_ar": "اكتشف أجهزة عملية وقيمة يومية لمنزلك.",
                "image_url": "/images/offers/offer-1.webp",
                "badge": "FEATURED",
                "sort_order": 1,
            },
            {
                "title": "Cooling made comfortable",
                "subtitle": "Find the right comfort for every room.",
                "title_ar": "راحة وانتعاش في كل غرفة",
                "subtitle_ar": "اكتشف حلول التبريد المناسبة لكل غرفة.",
                "image_url": "/images/offers/offer-2.webp",
                "badge": "COOLING",
                "sort_order": 2,
            },
            {
                "title": "Everyday kitchen essentials",
                "subtitle": "Smart helpers for the heart of your home.",
                "title_ar": "أساسيات مطبخك اليومية",
                "subtitle_ar": "أجهزة ذكية تساعدك في قلب منزلك.",
                "image_url": "/images/offers/offer-3.webp",
                "badge": "KITCHEN",
                "sort_order": 3,
            },
            {
                "title": "Better living starts here",
                "subtitle": "Explore our curated home appliance collection.",
                "title_ar": "حياة أفضل تبدأ من هنا",
                "subtitle_ar": "تسوق مجموعتنا المختارة من الأجهزة المنزلية.",
                "image_url": "/images/offers/offer-4.webp",
                "badge": "HOMEPICK SELECT",
                "sort_order": 4,
            },
        ]
        for item in offers:
            existing_offer = await db.scalar(select(Offer).where(Offer.title == item["title"]))
            if not existing_offer:
                db.add(Offer(**item, link_url="/en/products", is_active=True))
        await db.commit()
    async with from_url(get_settings().redis_url) as redis:
        await invalidate_catalog_cache(redis)
    print(
        f"Seeded {len(PRODUCTS)} catalog records and four initial offers (existing administrator content was retained)."
    )


if __name__ == "__main__":
    asyncio.run(main())
