"""Order placement and changes, shared by the checkout API and the AI assistant.

Prices, variants and stock always come from the database; nothing the client or the
assistant sends is trusted except product/variant IDs and quantities.
"""

import secrets
from decimal import Decimal
from typing import Any

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import Order, OrderAdjustment, OrderItem, PaymentTransaction, Product, ProductVariant, User
from app.schemas.products import CreateOrderRequest, OrderLineIn
from app.services.accelerator import engine
from app.services.payments.kashier import KashierError, create_payment_session

FREE_SHIPPING_FROM = Decimal("2000.00")
SHIPPING_FEE = Decimal("75.00")
MAX_PER_VARIANT = 20

# Orders the customer can still add products to.
UNPAID_ADDABLE = {"pending_payment", "payment_setup_failed"}   # nothing paid yet: change the order itself
PAID_ADDABLE = {"processing", "confirmed", "packed"}          # paid, not shipped: pay the difference

STATUS_TEXT = {
    "pending_payment": "waiting for payment",
    "payment_setup_failed": "waiting for payment (the payment page could not be opened; try again)",
    "payment_failed": "payment failed",
    "processing": "paid and being prepared",
    "confirmed": "confirmed and being prepared",
    "packed": "packed and about to ship",
    "shipped": "shipped and on its way",
    "delivered": "delivered",
    "completed": "completed",
    "manual_review": "being checked by our team",
}


def shipping_fee_for(subtotal: Decimal) -> Decimal:
    return Decimal("0.00") if subtotal >= FREE_SHIPPING_FROM else SHIPPING_FEE


async def resolve_lines(db: AsyncSession, items: list[OrderLineIn], existing: dict | None = None, *, lock: bool = True):
    """Validate lines against the database and price them.

    Returns (rows, subtotal) where rows are (product, variant, quantity, unit_price, line_total).
    `existing` maps (product_id, variant_id) -> quantity already on the order, so the
    per-variant limit also counts what the order already holds. Quotes pass lock=False:
    they only read, and the real change re-validates with row locks.
    """
    try:
        quantities = engine.aggregate_lines(items)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    product_ids = sorted({product_id for product_id, _ in quantities}, key=str)
    product_query = select(Product).where(Product.id.in_(product_ids), Product.is_active.is_(True)).order_by(Product.id)
    products = (await db.scalars(product_query.with_for_update() if lock else product_query)).all()
    products_by_id = {product.id: product for product in products}
    if len(products_by_id) != len(product_ids):
        raise HTTPException(status_code=400, detail="One or more products are unavailable")

    # Old web/mobile clients may not yet send variant_id. Resolve those lines to
    # the product's default active variant so inventory and price remain variant-safe.
    variant_query = select(ProductVariant).where(
        ProductVariant.product_id.in_(product_ids), ProductVariant.is_active.is_(True)
    ).order_by(ProductVariant.product_id, ProductVariant.position, ProductVariant.id)
    active_variants = (await db.scalars(variant_query.with_for_update() if lock else variant_query)).all()
    variants_by_id, default_variant_by_product = engine.variant_index(active_variants)

    resolved_quantities: dict[tuple, int] = {}
    for (product_id, variant_id), quantity in quantities.items():
        resolved_variant_id = variant_id or (
            default_variant_by_product[product_id].id if product_id in default_variant_by_product else None
        )
        if resolved_variant_id is not None:
            variant = variants_by_id.get(resolved_variant_id)
            if variant is None or variant.product_id != product_id:
                raise HTTPException(status_code=400, detail="The selected product variant is unavailable")
        resolved_key = (product_id, resolved_variant_id)
        resolved_quantities[resolved_key] = resolved_quantities.get(resolved_key, 0) + quantity
        if resolved_quantities[resolved_key] + (existing or {}).get(resolved_key, 0) > MAX_PER_VARIANT:
            raise HTTPException(status_code=422, detail="A product variant quantity cannot exceed 20 per order")

    subtotal = Decimal("0.00")
    item_rows = []
    for (product_id, variant_id), quantity in resolved_quantities.items():
        product = products_by_id[product_id]
        variant = variants_by_id.get(variant_id) if variant_id else None
        if variant_id and (variant is None or variant.product_id != product.id):
            raise HTTPException(status_code=400, detail="The selected variant does not belong to this product")
        stock = variant.stock_qty if variant else product.stock_qty
        price = variant.price if variant else product.price
        if stock < quantity:
            selected_label = variant.title if variant else product.name
            raise HTTPException(status_code=409, detail=f"Not enough stock for {selected_label}")
        line_total = price * quantity
        subtotal += line_total
        item_rows.append((product, variant, quantity, price, line_total))
    return item_rows, subtotal


def _order_item(order_id, product, variant, quantity, unit_price, line_total) -> OrderItem:
    return OrderItem(
        order_id=order_id, product_id=product.id,
        variant_id=variant.id if variant else None,
        variant_title=variant.title if variant else None,
        variant_sku=variant.sku if variant else None,
        variant_attributes=variant.attributes if variant else None,
        product_name=product.name, sku=variant.sku if variant else product.sku,
        quantity=quantity, unit_price=unit_price, line_total=line_total,
    )


def describe_rows(item_rows) -> list[dict[str, Any]]:
    return [
        {
            "product_id": str(product.id), "variant_id": str(variant.id) if variant else None,
            "product_name": product.name, "variant_title": variant.title if variant else None,
            "sku": variant.sku if variant else product.sku, "variant_sku": variant.sku if variant else None,
            "variant_attributes": variant.attributes if variant else None,
            "quantity": quantity, "unit_price": str(unit_price), "line_total": str(line_total),
        }
        for product, variant, quantity, unit_price, line_total in item_rows
    ]


async def quote_new_order(db: AsyncSession, items: list[OrderLineIn]) -> dict[str, Any]:
    """Price a new order without saving or locking anything."""
    item_rows, subtotal = await resolve_lines(db, items, lock=False)
    shipping_fee = shipping_fee_for(subtotal)
    return {"lines": describe_rows(item_rows), "subtotal": subtotal, "shipping_fee": shipping_fee,
            "total": subtotal + shipping_fee, "pay_now": subtotal + shipping_fee}


async def place_order(db: AsyncSession, user: User, payload: CreateOrderRequest,
                      expected_total: Decimal | None = None) -> dict[str, Any]:
    item_rows, subtotal = await resolve_lines(db, payload.items)
    shipping_fee = shipping_fee_for(subtotal)
    if expected_total is not None and subtotal + shipping_fee != expected_total:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Prices changed since you reviewed this order. Please review it again.")
    order_number = f"NH-{secrets.token_hex(6).upper()}"
    order = Order(
        order_number=order_number, user_id=user.id, status="pending_payment", payment_status="pending",
        subtotal=subtotal, shipping_fee=shipping_fee, total=subtotal + shipping_fee,
        shipping_name=payload.shipping_name, shipping_phone=payload.shipping_phone,
        shipping_address=payload.shipping_address, shipping_city=payload.shipping_city,
    )
    db.add(order)
    await db.flush()
    db.add(PaymentTransaction(order_id=order.id, provider=order.payment_provider, status="pending", amount=order.total, currency=order.currency))
    for product, variant, quantity, unit_price, line_total in item_rows:
        db.add(_order_item(order.id, product, variant, quantity, unit_price, line_total))
    await db.commit()
    try:
        payment_url = await create_payment_session(
            order_number=order.order_number,
            amount=order.total,
            customer_email=user.email or "",
            customer_id=str(user.id),
        )
    except KashierError as exc:
        order.status = "payment_setup_failed"
        await db.commit()
        raise HTTPException(
            status_code=503,
            detail=f"Order {order.order_number} was saved, but payment setup failed. Retry payment from this order or contact support. ({exc})",
        ) from exc
    return {
        "order_number": order.order_number,
        "status": order.status,
        "payment_status": order.payment_status,
        "subtotal": str(order.subtotal),
        "shipping_fee": str(order.shipping_fee),
        "total": str(order.total),
        "currency": order.currency,
        "payment_url": payment_url,
    }


async def _load_own_order(db: AsyncSession, user: User, order_number: str, *, lock: bool) -> Order:
    statement = (select(Order).options(selectinload(Order.items))
                 .where(Order.order_number == order_number.strip().upper(), Order.user_id == user.id))
    if lock:
        statement = statement.with_for_update()
    order = await db.scalar(statement)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


def addable_mode(order: Order) -> str | None:
    """'unpaid' (change the order), 'paid' (pay the difference) or None (can't add)."""
    if order.status in UNPAID_ADDABLE and order.payment_status == "pending":
        return "unpaid"
    if order.status in PAID_ADDABLE and order.payment_status == "paid":
        return "paid"
    return None


def _not_addable_detail(order: Order) -> str:
    if order.status in {"shipped", "delivered", "completed"}:
        return f"Order {order.order_number} has already {order.status}, so products can't be added. You can place a new order instead."
    return (f"Products can't be added to order {order.order_number} right now "
            f"(it is {STATUS_TEXT.get(order.status, order.status)}). You can place a new order instead.")


def _existing_quantities(order: Order) -> dict:
    existing: dict = {}
    for item in order.items:
        key = (item.product_id, item.variant_id)
        existing[key] = existing.get(key, 0) + item.quantity
    return existing


async def quote_add_items(db: AsyncSession, user: User, order_number: str, items: list[OrderLineIn]) -> dict[str, Any]:
    """Price adding items to an order without saving or locking anything."""
    order = await _load_own_order(db, user, order_number, lock=False)
    mode = addable_mode(order)
    if mode is None:
        raise HTTPException(status_code=409, detail=_not_addable_detail(order))
    item_rows, added = await resolve_lines(db, items, existing=_existing_quantities(order), lock=False)
    if mode == "unpaid":
        new_subtotal = order.subtotal + added
        new_total = new_subtotal + shipping_fee_for(new_subtotal)
        pay_now = new_total
    else:
        # Already paid: shipping stays as charged; the customer pays only the added products.
        new_subtotal = order.subtotal + added
        new_total = order.total + added
        pay_now = added
    return {"order_number": order.order_number, "mode": mode, "lines": describe_rows(item_rows),
            "added": added, "previous_total": order.total, "new_total": new_total, "pay_now": pay_now,
            "currency": order.currency}


async def add_items_to_order(db: AsyncSession, user: User, order_number: str, items: list[OrderLineIn],
                             expected_pay_now: Decimal | None = None) -> dict[str, Any]:
    order = await _load_own_order(db, user, order_number, lock=True)
    mode = addable_mode(order)
    if mode is None:
        await db.rollback()
        raise HTTPException(status_code=409, detail=_not_addable_detail(order))
    item_rows, added = await resolve_lines(db, items, existing=_existing_quantities(order))
    adjustments = await db.scalar(select(func.count(OrderAdjustment.id)).where(OrderAdjustment.order_id == order.id)) or 0

    if mode == "unpaid":
        previous_total = order.total
        new_subtotal = order.subtotal + added
        new_shipping = shipping_fee_for(new_subtotal)
        new_total = new_subtotal + new_shipping
        if expected_pay_now is not None and new_total != expected_pay_now:
            await db.rollback()
            raise HTTPException(status_code=409, detail="Prices changed since you reviewed this change. Please review it again.")
        for product, variant, quantity, unit_price, line_total in item_rows:
            db.add(_order_item(order.id, product, variant, quantity, unit_price, line_total))
        order.subtotal, order.shipping_fee, order.total = new_subtotal, new_shipping, new_total
        payment = await db.scalar(select(PaymentTransaction).where(PaymentTransaction.order_id == order.id).with_for_update())
        if payment is not None and payment.status == "pending":
            payment.amount = new_total
        db.add(OrderAdjustment(
            order_id=order.id, kind="revision", reference=f"{order.order_number}-R{adjustments + 1}",
            status="applied", amount=new_total, previous_total=previous_total, currency=order.currency,
            lines=describe_rows(item_rows),
        ))
        await db.commit()
        result = {"order_number": order.order_number, "mode": mode, "added": str(added),
                  "total": str(new_total), "pay_now": str(new_total), "currency": order.currency}
        try:
            result["payment_url"] = await create_payment_session(
                order_number=order.order_number, amount=order.total,
                customer_email=user.email or "", customer_id=str(user.id),
            )
            order.status = "pending_payment"
        except KashierError:
            order.status = "payment_setup_failed"
            result["payment_url"] = None
            result["payment_error"] = "The products were added, but the payment page could not be opened. Retry payment from your orders."
        await db.commit()
        return result

    # Paid order: the added products wait for their own payment of the difference.
    if expected_pay_now is not None and added != expected_pay_now:
        await db.rollback()
        raise HTTPException(status_code=409, detail="Prices changed since you reviewed this change. Please review it again.")
    adjustment = OrderAdjustment(
        order_id=order.id, kind="supplement", reference=f"{order.order_number}-A{adjustments + 1}",
        status="pending", amount=added, currency=order.currency, lines=describe_rows(item_rows),
    )
    db.add(adjustment)
    await db.commit()
    try:
        payment_url = await create_payment_session(
            order_number=adjustment.reference, amount=added,
            customer_email=user.email or "", customer_id=str(user.id),
            redirect_query=f"order={order.order_number}&addition={adjustment.reference}",
        )
    except KashierError as exc:
        adjustment.status = "payment_setup_failed"
        await db.commit()
        raise HTTPException(status_code=503, detail=f"The payment page for the added products could not be opened. Please try again. ({exc})") from exc
    return {"order_number": order.order_number, "mode": mode, "addition": adjustment.reference,
            "added": str(added), "total": str(order.total + added), "pay_now": str(added),
            "currency": order.currency, "payment_url": payment_url}


def order_summary(order: Order, adjustments: list[OrderAdjustment] | None = None) -> dict[str, Any]:
    return {
        "order_number": order.order_number,
        "status": order.status,
        "status_text": STATUS_TEXT.get(order.status, order.status.replace("_", " ")),
        "payment_status": order.payment_status,
        "total": str(order.total),
        "currency": order.currency,
        "created_at": order.created_at.isoformat() if order.created_at else None,
        "can_add_products": addable_mode(order) is not None,
        "items": [{"name": i.product_name, "variant": i.variant_title, "quantity": i.quantity} for i in order.items],
        "additions": [
            {"reference": a.reference, "amount": str(a.amount), "status": a.status,
             "items": [{"name": line.get("product_name"), "variant": line.get("variant_title"), "quantity": line.get("quantity")} for line in a.lines or []]}
            for a in (adjustments or []) if a.kind == "supplement"
        ],
    }
