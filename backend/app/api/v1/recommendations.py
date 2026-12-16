"""Product discovery from recent browser history and aggregate catalog views."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import case, distinct, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.products import rating_summaries
from app.db.session import get_db
from app.models import Product, ProductEvent
from app.schemas.products import ProductOut
from app.services.accelerator import engine

router = APIRouter(prefix="/products", tags=["catalog"])
ROW_SIZE = 14


class Recent(BaseModel):
    ids: list[UUID] = Field(max_length=12, default_factory=list)


class History(BaseModel):
    ids: list[UUID] = Field(max_length=200)


class Recommendations(BaseModel):
    related: list[ProductOut]
    also_viewed: list[ProductOut]
    fallback: bool


async def cards(db: AsyncSession, ids: list[UUID]) -> dict[UUID, ProductOut]:
    if not ids:
        return {}
    products = await db.scalars(
        select(Product)
        .where(Product.id.in_(ids), Product.is_active.is_(True))
        .options(selectinload(Product.variants))
    )
    scores = await rating_summaries(db, ids)
    return {
        p.id: ProductOut.model_validate(p).model_copy(
            update={**scores.get(p.id, {}), "has_variants": engine.has_active(p.variants)}
        )
        for p in products
    }


@router.post("/history", response_model=list[ProductOut])
async def history(payload: History, response: Response, db: AsyncSession = Depends(get_db)):
    # Resolve only IDs supplied by this browser. Never look up another visitor's history.
    response.headers["Cache-Control"] = "private, no-store"
    ids = list(dict.fromkeys(payload.ids))
    items = await cards(db, ids)
    return [items[i] for i in ids if i in items]


@router.post("/{slug}/recommendations", response_model=Recommendations)
async def recommendations(
    slug: str, payload: Recent, response: Response, db: AsyncSession = Depends(get_db)
):
    response.headers["Cache-Control"] = "private, no-store"
    current = await db.scalar(
        select(Product).where(Product.slug == slug, Product.is_active.is_(True))
    )
    if current is None:
        raise HTTPException(404, "Product not found")

    # A view must come from a distinct browser key. Exclude null keys and cart activity.
    event = ProductEvent
    cutoff = datetime.now(UTC) - timedelta(days=90)
    views = (event.event_type == "view", event.created_at >= cutoff, event.session_key.is_not(None))
    viewers = select(event.session_key).where(*views, event.product_id == current.id)
    shared = func.count(distinct(event.session_key))
    candidates = select(Product.id).where(Product.is_active.is_(True), Product.id != current.id)
    also = list(
        await db.scalars(
            candidates.join(event, event.product_id == Product.id)
            .where(*views, event.session_key.in_(viewers))
            .group_by(Product.id)
            .having(shared >= 2)
            .order_by(shared.desc(), func.max(event.created_at).desc(), Product.id)
            .limit(ROW_SIZE)
        )
    )

    # Put recent interests first, retaining the current category for first-time visitors.
    categories = dict(
        (
            await db.execute(
                select(Product.id, Product.category).where(
                    Product.id.in_(payload.ids), Product.is_active.is_(True)
                )
            )
        ).all()
    )
    interests = [categories[i] for i in payload.ids if i in categories and i != current.id]
    interests.append(current.category)
    ranks = {category: rank for rank, category in enumerate(dict.fromkeys(interests))}
    distance = func.abs(Product.price - current.price)
    related = list(
        await db.scalars(
            candidates.order_by(
                case(ranks, value=Product.category, else_=len(ranks)),
                Product.id.in_(payload.ids),
                Product.id.in_(also),
                Product.featured.desc(),
                distance,
                Product.id,
            ).limit(ROW_SIZE)
        )
    )

    fallback = not also
    if fallback:
        also = list(
            await db.scalars(
                candidates.order_by(
                    (Product.category != current.category),
                    Product.id.in_(related),
                    distance,
                    Product.id,
                ).limit(ROW_SIZE)
            )
        )
    items = await cards(db, list(set(related + also)))
    return Recommendations(
        related=[items[i] for i in related if i in items],
        also_viewed=[items[i] for i in also if i in items],
        fallback=fallback,
    )
