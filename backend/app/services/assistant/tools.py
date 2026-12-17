"""The assistant's tools: the only things it can do.

Read-only tools look up products, offers and the customer's own orders. The two ordering
tools never write anything: they price the request and store a pending action that runs
only when the customer taps Confirm (see app/api/v1/assistant.py).
"""

import json
import re
import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Offer, Order, OrderAdjustment, Product, Review, User
from app.schemas.products import CreateOrderRequest, OrderLineIn
from app.services.orders import order_summary, quote_add_items, quote_new_order

ACTION_TTL_SECONDS = 15 * 60
MAX_CARDS = 6

_ITEMS_SCHEMA = {
    "type": "array",
    "minItems": 1,
    "maxItems": 10,
    "items": {
        "type": "object",
        "properties": {
            "product_slug": {"type": "string", "description": "The product's slug from search_products or get_product."},
            "variant": {"type": "string", "description": "Optional variant ID or variant title/colour from get_product."},
            "quantity": {"type": "integer", "minimum": 1, "maximum": 20},
        },
        "required": ["product_slug", "quantity"],
    },
}

TOOL_SCHEMAS: list[dict[str, Any]] = [
    {"type": "function", "function": {
        "name": "search_products",
        "description": "Search the Homepick catalog. The catalog is in English, so pass short English keywords (translate Arabic).",
        "parameters": {"type": "object", "properties": {
            "query": {"type": "string", "description": "1-4 English keywords, e.g. 'espresso machine' or 'air fryer'."},
            "category": {"type": "string", "description": "Optional exact category name."},
            "max_price": {"type": "number", "description": "Optional maximum price in EGP."},
            "limit": {"type": "integer", "minimum": 1, "maximum": 6},
        }, "required": ["query"]},
    }},
    {"type": "function", "function": {
        "name": "get_product",
        "description": "Full details of one product: description, price, stock, rating and its variants (with IDs).",
        "parameters": {"type": "object", "properties": {"product_slug": {"type": "string"}}, "required": ["product_slug"]},
    }},
    {"type": "function", "function": {
        "name": "list_offers",
        "description": "The store's current offers and promotions.",
        "parameters": {"type": "object", "properties": {}},
    }},
    {"type": "function", "function": {
        "name": "list_my_orders",
        "description": "The signed-in customer's most recent orders with their status.",
        "parameters": {"type": "object", "properties": {"limit": {"type": "integer", "minimum": 1, "maximum": 5}}},
    }},
    {"type": "function", "function": {
        "name": "track_order",
        "description": "Status, items and payment of one of the signed-in customer's orders.",
        "parameters": {"type": "object", "properties": {"order_number": {"type": "string", "description": "e.g. NH-1A2B3C4D5E6F"}},
                       "required": ["order_number"]},
    }},
    {"type": "function", "function": {
        "name": "get_saved_shipping_details",
        "description": "The shipping name, phone, address and city the signed-in customer used last time, to suggest for a new order.",
        "parameters": {"type": "object", "properties": {}},
    }},
    {"type": "function", "function": {
        "name": "prepare_new_order",
        "description": ("Prepare a new order for the customer to confirm. Nothing is placed until the customer taps "
                        "Confirm on the summary card. Ask for any missing shipping details first."),
        "parameters": {"type": "object", "properties": {
            "items": _ITEMS_SCHEMA,
            "shipping_name": {"type": "string"},
            "shipping_phone": {"type": "string"},
            "shipping_address": {"type": "string", "description": "Street, building, floor/apartment."},
            "shipping_city": {"type": "string"},
        }, "required": ["items", "shipping_name", "shipping_phone", "shipping_address", "shipping_city"]},
    }},
    {"type": "function", "function": {
        "name": "prepare_add_to_order",
        "description": ("Prepare adding products to one of the customer's orders that has not shipped yet. The customer "
                        "confirms on the summary card; for a paid order they pay only the difference."),
        "parameters": {"type": "object", "properties": {
            "order_number": {"type": "string"},
            "items": _ITEMS_SCHEMA,
        }, "required": ["order_number", "items"]},
    }},
]

TOOL_NAMES = {schema["function"]["name"] for schema in TOOL_SCHEMAS}


@dataclass
class ToolContext:
    db: AsyncSession
    redis: Any
    user: User | None
    conversation_id: str
    cards: list[dict[str, Any]] = field(default_factory=list)
    action: dict[str, Any] | None = None
    login_required: bool = False

    def add_card(self, card: dict[str, Any]) -> None:
        key = (card.get("type"), card.get("slug") or card.get("order_number") or card.get("id"))
        if len(self.cards) < MAX_CARDS and key not in {(c.get("type"), c.get("slug") or c.get("order_number") or c.get("id")) for c in self.cards}:
            self.cards.append(card)


def _money(value: Decimal | None) -> str | None:
    return None if value is None else f"{value:.2f}"


def _product_card(product: Product) -> dict[str, Any]:
    return {"type": "product", "slug": product.slug, "name": product.name, "price": _money(product.price),
            "compare_at_price": _money(product.compare_at_price), "image_url": product.image_url,
            "in_stock": product.stock_qty > 0, "badge": product.badge, "category": product.category}


class LoginRequired(Exception):
    pass


def _require_user(ctx: ToolContext) -> User:
    if ctx.user is None:
        ctx.login_required = True
        raise LoginRequired
    return ctx.user


# ------------------------------------------------------------------------------- read-only tools
async def search_products(ctx: ToolContext, query: str = "", category: str | None = None,
                          max_price: float | None = None, limit: int = 4) -> dict[str, Any]:
    words = [w for w in re.findall(r"[\w-]+", (query or "").lower()) if len(w) >= 2][:6]
    limit = max(1, min(int(limit or 4), 6))
    statement = select(Product).where(Product.is_active.is_(True))
    if words:
        statement = statement.where(or_(*[
            or_(Product.name.ilike(f"%{w}%"), Product.category.ilike(f"%{w}%"), Product.description.ilike(f"%{w}%"))
            for w in words
        ]))
    if category:
        statement = statement.where(Product.category.ilike(category.strip()))
    if max_price:
        statement = statement.where(Product.price <= Decimal(str(max_price)))
    candidates = (await ctx.db.scalars(statement.order_by(Product.featured.desc(), Product.name).limit(60))).all()

    def score(product: Product) -> tuple:
        name, cat, desc = product.name.lower(), product.category.lower(), (product.description or "").lower()
        coverage = sum(1 for w in words if w in name or w in cat or w in desc)
        hits = sum(3 * (w in name) + 2 * (w in cat) + (w in desc) for w in words)
        return (-coverage, -hits, product.stock_qty <= 0, product.price)

    ranked = sorted(candidates, key=score)
    if words and ranked:
        # Keep only products matching as many of the words as the best match
        # (so "espresso machine" doesn't also return a washing machine).
        best_coverage = -score(ranked[0])[0]
        ranked = [p for p in ranked if -score(p)[0] == best_coverage]
    results = ranked[:limit]
    for product in results:
        ctx.add_card(_product_card(product))
    return {"count": len(results), "products": [
        {"slug": p.slug, "name": p.name, "category": p.category, "price_egp": _money(p.price),
         "was_price_egp": _money(p.compare_at_price), "in_stock": p.stock_qty > 0, "badge": p.badge}
        for p in results
    ]}


async def get_product(ctx: ToolContext, product_slug: str) -> dict[str, Any]:
    product = await ctx.db.scalar(select(Product).options(selectinload(Product.variants))
                                  .where(Product.slug == product_slug.strip(), Product.is_active.is_(True)))
    if not product:
        return {"error": "No product with that slug. Use search_products first."}
    count, average = (await ctx.db.execute(
        select(func.count(Review.id), func.avg(Review.rating)).where(Review.product_id == product.id)
    )).one()
    ctx.add_card(_product_card(product))
    return {
        "slug": product.slug, "name": product.name, "brand": product.brand, "category": product.category,
        "price_egp": _money(product.price), "was_price_egp": _money(product.compare_at_price),
        "in_stock": product.stock_qty > 0, "description": (product.description or "")[:900],
        "rating": {"average": round(float(average), 1), "reviews": count} if count else None,
        "variants": [
            {"id": str(v.id), "title": v.title, "colour": v.color_name, "price_egp": _money(v.price),
             "in_stock": v.stock_qty > 0, "default": v.is_default}
            for v in sorted(product.variants, key=lambda v: v.position) if v.is_active
        ],
    }


async def list_offers(ctx: ToolContext) -> dict[str, Any]:
    now = datetime.now(UTC)
    rows = (await ctx.db.scalars(
        select(Offer).where(Offer.is_active.is_(True),
                            or_(Offer.starts_at.is_(None), Offer.starts_at <= now),
                            or_(Offer.ends_at.is_(None), Offer.ends_at > now))
        .order_by(Offer.sort_order.asc(), Offer.created_at.desc()).limit(6)
    )).all()
    for row in rows:
        ctx.add_card({"type": "offer", "id": str(row.id), "title": row.title, "subtitle": row.subtitle,
                      "title_ar": row.title_ar, "subtitle_ar": row.subtitle_ar, "image_url": row.image_url,
                      "link_url": row.link_url, "badge": row.badge})
    return {"count": len(rows), "offers": [
        {"title": r.title, "subtitle": r.subtitle, "title_ar": r.title_ar, "subtitle_ar": r.subtitle_ar,
         "badge": r.badge, "ends_at": r.ends_at.date().isoformat() if r.ends_at else None}
        for r in rows
    ]}


async def _adjustments(db: AsyncSession, order_ids: list) -> dict:
    if not order_ids:
        return {}
    rows = (await db.scalars(select(OrderAdjustment).where(OrderAdjustment.order_id.in_(order_ids))
                             .order_by(OrderAdjustment.created_at))).all()
    grouped: dict = {}
    for row in rows:
        grouped.setdefault(row.order_id, []).append(row)
    return grouped


async def list_my_orders(ctx: ToolContext, limit: int = 3) -> dict[str, Any]:
    user = _require_user(ctx)
    orders = (await ctx.db.scalars(
        select(Order).options(selectinload(Order.items)).where(Order.user_id == user.id)
        .order_by(Order.created_at.desc()).limit(max(1, min(int(limit or 3), 5)))
    )).all()
    adjustments = await _adjustments(ctx.db, [o.id for o in orders])
    summaries = [order_summary(o, adjustments.get(o.id)) for o in orders]
    for summary in summaries:
        ctx.add_card({"type": "order", **summary})
    return {"count": len(summaries), "orders": summaries}


async def track_order(ctx: ToolContext, order_number: str) -> dict[str, Any]:
    user = _require_user(ctx)
    order = await ctx.db.scalar(select(Order).options(selectinload(Order.items))
                                .where(Order.order_number == order_number.strip().upper(), Order.user_id == user.id))
    if not order:
        return {"error": "No order with that number on this account. Use list_my_orders to see the customer's orders."}
    summary = order_summary(order, (await _adjustments(ctx.db, [order.id])).get(order.id))
    ctx.add_card({"type": "order", **summary})
    return summary


async def get_saved_shipping_details(ctx: ToolContext) -> dict[str, Any]:
    user = _require_user(ctx)
    last = await ctx.db.scalar(select(Order).where(Order.user_id == user.id).order_by(Order.created_at.desc()).limit(1))
    if last:
        return {"shipping_name": last.shipping_name, "shipping_phone": last.shipping_phone,
                "shipping_address": last.shipping_address, "shipping_city": last.shipping_city,
                "note": "From the customer's last order; confirm with the customer before using."}
    return {"shipping_name": user.name, "shipping_phone": user.phone, "shipping_address": None, "shipping_city": None,
            "note": "No previous order; ask the customer for the address and city."}


# ------------------------------------------------------------------------------- ordering tools
async def _resolve_items(ctx: ToolContext, items: list[dict[str, Any]]) -> tuple[list[OrderLineIn], list[str]]:
    lines, problems = [], []
    for raw in items or []:
        slug = str(raw.get("product_slug") or "").strip()
        product = await ctx.db.scalar(select(Product).options(selectinload(Product.variants))
                                      .where(Product.slug == slug, Product.is_active.is_(True)))
        if not product:
            problems.append(f"Unknown product '{slug}'. Use search_products to find it.")
            continue
        variant_id = None
        wanted = str(raw.get("variant") or "").strip()
        active = [v for v in product.variants if v.is_active]
        if wanted:
            match = None
            try:
                match = next((v for v in active if v.id == UUID(wanted)), None)
            except ValueError:
                lowered = wanted.lower()
                match = next((v for v in active if v.title.lower() == lowered or (v.color_name or "").lower() == lowered), None) \
                    or next((v for v in active if lowered in v.title.lower()), None)
            if match is None:
                problems.append(f"'{product.name}' has no variant '{wanted}'. Options: " + ", ".join(v.title for v in active))
                continue
            variant_id = match.id
        try:
            quantity = int(raw.get("quantity") or 1)
        except (TypeError, ValueError):
            quantity = 1
        lines.append(OrderLineIn(product_id=product.id, variant_id=variant_id, quantity=max(1, min(quantity, 20))))
    return lines, problems


async def _store_action(ctx: ToolContext, action: dict[str, Any]) -> dict[str, Any]:
    action_id = secrets.token_urlsafe(18)
    record = {**action, "id": action_id, "user_id": str(ctx.user.id), "conversation_id": ctx.conversation_id}
    await ctx.redis.setex(f"assistant:action:{action_id}", ACTION_TTL_SECONDS, json.dumps(record, default=str))
    card = {key: value for key, value in record.items() if key not in {"user_id", "payload", "conversation_id"}}
    ctx.action = card
    return card


def _http_error(exc: HTTPException) -> dict[str, Any]:
    return {"error": str(exc.detail)}


async def prepare_new_order(ctx: ToolContext, items: list[dict[str, Any]], shipping_name: str = "",
                            shipping_phone: str = "", shipping_address: str = "", shipping_city: str = "") -> dict[str, Any]:
    _require_user(ctx)
    lines, problems = await _resolve_items(ctx, items)
    if problems:
        return {"error": " ".join(problems)}
    try:
        request = CreateOrderRequest(items=lines, shipping_name=shipping_name.strip(), shipping_phone=shipping_phone.strip(),
                                     shipping_address=shipping_address.strip(), shipping_city=shipping_city.strip())
    except ValidationError as exc:
        fields = sorted({str(error["loc"][0]) for error in exc.errors()})
        return {"error": "Missing or too short: " + ", ".join(fields) + ". Ask the customer for these details."}
    try:
        quote = await quote_new_order(ctx.db, request.items)
    except HTTPException as exc:
        return _http_error(exc)
    card = await _store_action(ctx, {
        "kind": "new_order", "currency": "EGP",
        "lines": quote["lines"], "subtotal": _money(quote["subtotal"]), "shipping_fee": _money(quote["shipping_fee"]),
        "total": _money(quote["total"]), "pay_now": _money(quote["pay_now"]),
        "shipping": {"name": request.shipping_name, "phone": request.shipping_phone,
                     "address": request.shipping_address, "city": request.shipping_city},
        "payload": {"request": request.model_dump(mode="json")},
    })
    return {"status": "awaiting_customer_confirmation",
            "message": "A summary card is shown. The order is placed only when the customer taps Confirm.",
            "total_egp": card["total"]}


async def prepare_add_to_order(ctx: ToolContext, order_number: str, items: list[dict[str, Any]]) -> dict[str, Any]:
    user = _require_user(ctx)
    lines, problems = await _resolve_items(ctx, items)
    if problems:
        return {"error": " ".join(problems)}
    try:
        quote = await quote_add_items(ctx.db, user, order_number, lines)
    except HTTPException as exc:
        return _http_error(exc)
    card = await _store_action(ctx, {
        "kind": "add_to_order", "currency": quote["currency"], "order_number": quote["order_number"],
        "mode": quote["mode"], "lines": quote["lines"], "added": _money(quote["added"]),
        "previous_total": _money(quote["previous_total"]), "total": _money(quote["new_total"]),
        "pay_now": _money(quote["pay_now"]),
        "payload": {"order_number": quote["order_number"], "items": [line.model_dump(mode="json") for line in lines]},
    })
    note = ("The order is already paid, so the customer pays only the difference."
            if quote["mode"] == "paid" else "The order isn't paid yet; its total will be updated.")
    return {"status": "awaiting_customer_confirmation", "message": "A summary card is shown. " + note,
            "pay_now_egp": card["pay_now"]}


HANDLERS = {
    "search_products": search_products, "get_product": get_product, "list_offers": list_offers,
    "list_my_orders": list_my_orders, "track_order": track_order,
    "get_saved_shipping_details": get_saved_shipping_details,
    "prepare_new_order": prepare_new_order, "prepare_add_to_order": prepare_add_to_order,
}


async def run_tool(ctx: ToolContext, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    handler = HANDLERS.get(name)
    if handler is None:
        return {"error": f"Unknown tool '{name}'."}
    allowed = handler.__code__.co_varnames[1:handler.__code__.co_argcount]
    kwargs = {key: value for key, value in (arguments or {}).items() if key in allowed}
    try:
        return await handler(ctx, **kwargs)
    except LoginRequired:
        return {"error": "The customer is not signed in. Ask them to sign in (a Sign in button is shown), then try again."}
    except HTTPException as exc:
        return _http_error(exc)
    except (TypeError, ValueError) as exc:
        return {"error": f"Invalid arguments: {exc}"}
