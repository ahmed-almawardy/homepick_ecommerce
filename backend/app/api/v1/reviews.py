"""Anonymous reads, authenticated purchase checks and verified-buyer submissions."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from redis.asyncio import Redis
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_redis
from app.db.session import get_db
from app.models import Order, OrderItem, Product, ProductVariant, Review, User
from app.services.catalog_cache import invalidate_catalog_cache

router = APIRouter(prefix="/products/{slug}/reviews", tags=["reviews"])


class Submission(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    variant_id: UUID | None = None
    rating: int = Field(strict=True, ge=1, le=5)
    comment: str = Field(min_length=1, max_length=2000, pattern=r"^[^\x00]+$")


class PublicReview(BaseModel):
    id: UUID
    rating: int
    comment: str
    variant_id: UUID | None
    variant_title: str | None
    created_at: datetime


class Page(BaseModel):
    items: list[PublicReview]
    total: int


async def product_id_for(slug: str, db: AsyncSession) -> UUID:
    pid = await db.scalar(
        select(Product.id).where(Product.slug == slug, Product.is_active.is_(True))
    )
    if pid is None:
        raise HTTPException(404, "Product not found")
    return pid


def purchases(pid: UUID, uid: UUID):
    # The payment callback can place a paid order in manual review if stock is unavailable.
    return (
        select(OrderItem)
        .join(Order, Order.id == OrderItem.order_id)
        .where(
            OrderItem.product_id == pid,
            OrderItem.quantity > 0,
            Order.user_id == uid,
            Order.payment_status == "paid",
            Order.status.in_(
                ("processing", "confirmed", "packed", "shipped", "delivered", "completed")
            ),
        )
    )


@router.get("", response_model=Page)
async def read_reviews(
    slug: str,
    variant_id: UUID | None = None,
    page: int = Query(1, ge=1, le=1000000),
    db: AsyncSession = Depends(get_db),
):
    pid = await product_id_for(slug, db)
    criteria = [Review.product_id == pid]
    if variant_id is not None:
        criteria.append(Review.variant_id == variant_id)
    total = await db.scalar(select(func.count(Review.id)).where(*criteria))
    rows = await db.execute(
        select(
            Review.id,
            Review.rating,
            Review.comment,
            Review.created_at,
            Review.variant_id,
            OrderItem.variant_title,
        )
        .join(OrderItem, OrderItem.id == Review.order_item_id)
        .where(*criteria)
        .order_by(Review.created_at.desc(), Review.id.desc())
        .offset((page - 1) * 6)
        .limit(6)
    )
    return {"total": total, "items": rows.mappings().all()}


@router.get("/eligibility")
async def eligibility(
    slug: str,
    response: Response,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    response.headers["Cache-Control"] = "private, no-store"
    pid = await product_id_for(slug, db)
    bought = await db.scalars(
        purchases(pid, user.id).with_only_columns(OrderItem.variant_id).distinct()
    )
    written = await db.scalars(
        select(Review.variant_id).where(Review.product_id == pid, Review.user_id == user.id)
    )
    return {"purchased": bought.all(), "reviewed": written.all()}


@router.post("", status_code=201)
async def submit_review(
    slug: str,
    payload: Submission,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    redis: Redis = Depends(get_redis),
):
    pid = await product_id_for(slug, db)
    if payload.variant_id is not None:
        if not await db.scalar(
            select(ProductVariant.id).where(
                ProductVariant.id == payload.variant_id,
                ProductVariant.product_id == pid,
                ProductVariant.is_active.is_(True),
            )
        ):
            raise HTTPException(422, "Unknown variant for this product")
    line = await db.scalar(
        purchases(pid, user.id)
        .where(OrderItem.variant_id == payload.variant_id)
        .order_by(Order.created_at.desc())
        .limit(1)
        .with_for_update(of=Order)
    )
    if line is None:
        raise HTTPException(403, "A verified purchase of this item is required")
    review_id = await db.scalar(
        insert(Review)
        .values(
            product_id=pid,
            user_id=user.id,
            variant_id=line.variant_id,
            order_item_id=line.id,
            rating=payload.rating,
            comment=payload.comment,
        )
        .on_conflict_do_nothing()
        .returning(Review.id)
    )
    if review_id is None:
        raise HTTPException(409, "Already reviewed")
    await db.commit()
    await invalidate_catalog_cache(redis)
    return {"id": review_id}
