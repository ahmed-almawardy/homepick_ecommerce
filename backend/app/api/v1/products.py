import hashlib
import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from redis.asyncio import Redis
from redis.exceptions import RedisError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.services.accelerator import engine
from app.api.deps import get_redis
from app.db.session import get_db
from app.models import Product, Review
from app.schemas.products import ProductDetailOut, ProductOut, ProductPage

router = APIRouter(prefix="/products", tags=["catalog"])


async def rating_summaries(db: AsyncSession, product_ids, *, by_variant=False):
    if not product_ids:
        return {}
    group = Review.variant_id if by_variant else Review.product_id
    results = await db.execute(
        select(group, func.count(Review.id), func.avg(Review.rating))
        .where(Review.product_id.in_(product_ids)).group_by(group)
    )
    return {key: {"rating_count": count, "rating_average": round(float(mean), 2)}
            for key, count, mean in results}


@router.get("", response_model=ProductPage)
async def list_products(
    q: str | None = None,
    category: str | None = None,
    featured: bool | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(12, ge=1, le=60),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    cache_material = json.dumps(
        {"q": q, "category": category, "featured": featured, "page": page, "page_size": page_size},
        sort_keys=True, separators=(",", ":"),
    )
    cache_key = f"catalog:products:{hashlib.sha256(cache_material.encode()).hexdigest()}"
    try:
        cached = await redis.get(cache_key)
        if cached:
            return ProductPage.model_validate_json(cached)
    except (RedisError, ValueError):
        pass

    statement = select(Product).where(Product.is_active.is_(True))
    count_statement = select(func.count(Product.id)).where(Product.is_active.is_(True))
    if q:
        term = f"%{q.strip()}%"
        filter_expr = or_(Product.name.ilike(term), Product.description.ilike(term), Product.sku.ilike(term))
        statement = statement.where(filter_expr)
        count_statement = count_statement.where(filter_expr)
    if category:
        statement = statement.where(Product.category.ilike(category.strip()))
        count_statement = count_statement.where(Product.category.ilike(category.strip()))
    if featured is not None:
        statement = statement.where(Product.featured.is_(featured))
        count_statement = count_statement.where(Product.featured.is_(featured))
    total = await db.scalar(count_statement) or 0
    products = (await db.scalars(statement.options(selectinload(Product.variants)).order_by(Product.featured.desc(), Product.created_at.desc(), Product.sku).offset((page - 1) * page_size).limit(page_size))).all()
    ratings = await rating_summaries(db, [p.id for p in products])
    result = ProductPage(items=[
        ProductOut.model_validate(p).model_copy(update={**ratings.get(p.id, {}), "has_variants": engine.has_active(p.variants)})
        for p in products
    ], total=total, page=page, page_size=page_size)
    try:
        await redis.setex(cache_key, 60, result.model_dump_json())
    except RedisError:
        pass
    return result


@router.get("/categories", response_model=list[str])
async def list_categories(db: AsyncSession = Depends(get_db), redis: Redis = Depends(get_redis)):
    try:
        cached = await redis.get("catalog:categories")
        if cached:
            return json.loads(cached)
    except (RedisError, json.JSONDecodeError):
        pass
    rows = await db.scalars(select(Product.category).where(Product.is_active.is_(True)).distinct().order_by(Product.category))
    result = list(rows.all())
    try:
        await redis.setex("catalog:categories", 300, json.dumps(result))
    except RedisError:
        pass
    return result


@router.get("/{slug}", response_model=ProductDetailOut)
async def get_product(slug: str, db: AsyncSession = Depends(get_db), redis: Redis = Depends(get_redis)):
    cache_key = f"catalog:product:{slug}"
    try:
        cached = await redis.get(cache_key)
        if cached:
            return ProductDetailOut.model_validate_json(cached)
    except (RedisError, ValueError):
        pass
    product = await db.scalar(select(Product).options(selectinload(Product.variants)).where(Product.slug == slug, Product.is_active.is_(True)))
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    product_data = ProductOut.model_validate(product).model_dump()
    product_data["has_variants"] = engine.has_active(product.variants)
    product_data.update((await rating_summaries(db, [product.id])).get(product.id, {}))
    option_ratings = await rating_summaries(db, [product.id], by_variant=True)
    result = ProductDetailOut(
        **product_data,
        images=(product.images or ([{"type": "image", "url": product.image_url, "alt": product.name, "sort_order": 0}] if product.image_url else [])),
        variants=[{
            **option_ratings.get(variant.id, {}),
            "id": variant.id, "sku": variant.sku, "title": variant.title,
            "color_name": variant.color_name, "color_hex": variant.color_hex,
            "price": variant.price, "compare_at_price": variant.compare_at_price,
            "stock_qty": variant.stock_qty, "description": variant.description,
            "attributes": variant.attributes or {}, "media": variant.media or [],
            "image_url": variant.image_url, "position": variant.position,
            "is_default": variant.is_default,
        } for variant in sorted(product.variants, key=lambda variant: (not variant.is_default, variant.position)) if variant.is_active],
    )
    try:
        await redis.setex(cache_key, 120, result.model_dump_json())
    except RedisError:
        pass
    return result
