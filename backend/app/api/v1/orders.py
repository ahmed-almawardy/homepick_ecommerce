from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from pathlib import Path

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models import Order, OrderAdjustment, User
from app.schemas.products import CreateOrderRequest
from app.services.orders import place_order
from app.services.payments.kashier import KashierError, create_payment_session

router = APIRouter(prefix="/orders", tags=["orders & checkout"])


@router.post("")
async def create_order(payload: CreateOrderRequest, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    return await place_order(db, user, payload)


@router.get("")
async def list_orders(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    orders = (await db.scalars(
        select(Order).options(selectinload(Order.items))
        .where(Order.user_id == user.id)
        .order_by(Order.created_at.desc()).limit(50)
    )).all()
    return [
        {
            "order_number": order.order_number,
            "status": order.status,
            "payment_status": order.payment_status,
            "subtotal": str(order.subtotal),
            "shipping_fee": str(order.shipping_fee),
            "total": str(order.total),
            "currency": order.currency,
            "created_at": order.created_at.isoformat() if order.created_at else None,
            "receipt_available": bool(order.receipt_path and Path(order.receipt_path).is_file()),
            "items": [
                {"product_name": item.product_name, "variant_title": item.variant_title, "sku": item.sku, "quantity": item.quantity, "line_total": str(item.line_total)}
                for item in order.items
            ],
        }
        for order in orders
    ]


@router.post("/{order_number}/payment-session")
async def retry_payment_session(
    order_number: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = await db.scalar(select(Order).where(Order.order_number == order_number, Order.user_id == user.id).with_for_update())
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.payment_status != "pending" or order.status not in {"payment_setup_failed", "pending_payment"}:
        raise HTTPException(status_code=409, detail="This order is not awaiting payment")
    try:
        payment_url = await create_payment_session(
            order_number=order.order_number,
            amount=order.total,
            customer_email=user.email or "",
            customer_id=str(user.id),
        )
    except KashierError as exc:
        raise HTTPException(status_code=503, detail=f"Payment is temporarily unavailable: {exc}") from exc
    order.status = "pending_payment"
    await db.commit()
    return {"order_number": order.order_number, "payment_url": payment_url}


@router.get("/{order_number}/receipt.pdf")
async def download_receipt(
    order_number: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = await db.scalar(
        select(Order).where(Order.order_number == order_number, Order.user_id == user.id)
    )
    if not order or not order.receipt_path or not Path(order.receipt_path).is_file():
        raise HTTPException(status_code=404, detail="Receipt is not available yet")
    return FileResponse(
        order.receipt_path, media_type="application/pdf",
        filename=f"HOMEPICK-{order.order_number}-receipt.pdf",
    )


@router.get("/{order_number}")
async def get_order(order_number: str, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    order = await db.scalar(
        select(Order).options(selectinload(Order.items)).where(Order.order_number == order_number, Order.user_id == user.id)
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    additions = (await db.scalars(
        select(OrderAdjustment).where(OrderAdjustment.order_id == order.id, OrderAdjustment.kind == "supplement")
        .order_by(OrderAdjustment.created_at)
    )).all()
    return {
        "additions": [{"reference": a.reference, "amount": str(a.amount), "status": a.status} for a in additions],
        "order_number": order.order_number, "status": order.status, "payment_status": order.payment_status,
        "subtotal": str(order.subtotal), "shipping_fee": str(order.shipping_fee), "total": str(order.total),
        "currency": order.currency,
        "items": [{"product_name": i.product_name, "variant_title": i.variant_title, "variant_sku": i.variant_sku, "variant_attributes": i.variant_attributes, "sku": i.sku, "quantity": i.quantity, "unit_price": str(i.unit_price), "line_total": str(i.line_total)} for i in order.items],
    }
