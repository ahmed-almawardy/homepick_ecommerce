from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import update

from app.api.deps import get_current_user, get_redis
from app.db.session import get_db
from app.main import app
from app.models import Order, OrderItem, Product, ProductVariant, User


class Cache:
    def __init__(self):
        self.cache = {}

    async def exists(self, key):
        return False

    async def get(self, key):
        return self.cache.get(key)

    async def setex(self, key, ttl, data):
        self.cache[key] = data

    async def scan_iter(self, **kwargs):
        for key in list(self.cache):
            yield key

    async def delete(self, *keys):
        for key in keys:
            self.cache.pop(key, None)


@pytest_asyncio.fixture
async def shop(postgres_sessions):
    buyer = User(name="Private Buyer", email="hidden@example.com")
    stranger = User(name="Non Buyer")
    product = Product(sku="espresso", slug="espresso", name="Espresso", category="Coffee", price=10)
    base = Product(sku="plain", slug="plain", name="Plain", category="Coffee", price=10)
    product.variants = [
        ProductVariant(sku=i, title=i, price=10, is_active=True, position=n)
        for n, i in enumerate(["Sage", "Orange"])
    ]
    async with postgres_sessions() as db:
        db.add_all([product, base, buyer, stranger])
        await db.flush()
        order = Order(
            order_number="ONE",
            user_id=buyer.id,
            status="processing",
            payment_status="paid",
            subtotal=20,
            total=20,
            shipping_name="customer",
            shipping_phone="101",
            shipping_address="Secret address",
            shipping_city="Cairo",
        )
        db.add(order)
        await db.flush()
        for p, v in [(product, product.variants[0]), (base, None)]:
            db.add(
                OrderItem(
                    order_id=order.id,
                    product_id=p.id,
                    variant_id=v.id if v else None,
                    variant_title=v.title if v else None,
                    product_name=p.name,
                    sku=p.sku,
                    quantity=1,
                    unit_price=10,
                    line_total=10,
                )
            )
        await db.commit()

    cache = Cache()

    async def session():
        async with postgres_sessions() as db:
            yield db

    app.dependency_overrides[get_db] = session
    app.dependency_overrides[get_redis] = lambda: cache
    try:
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test/api/v1/products/"
        ) as client:
            yield client, buyer, stranger, product.variants
    finally:
        for dep in [get_db, get_redis, get_current_user]:
            app.dependency_overrides.pop(dep, None)


@pytest.mark.asyncio
async def test_verified_variant_public_reads_and_cache(shop):
    client, buyer, stranger, variants = shop
    sage, orange = [str(v.id) for v in variants]
    url = "espresso/reviews"
    data = {"rating": 4, "comment": "  ممتاز  ", "variant_id": sage}
    assert (await client.get(url)).json() == {"items": [], "total": 0}
    assert (await client.get("espresso")).json()["rating_count"] == 0
    assert (await client.post(url, json=data)).status_code == 401
    assert (await client.get(url + "/eligibility")).status_code == 401
    app.dependency_overrides[get_current_user] = lambda: stranger
    assert (await client.post(url, json=data)).status_code == 403
    app.dependency_overrides[get_current_user] = lambda: buyer
    assert (await client.post(url, json=dict(data, variant_id=orange))).status_code == 403
    assert (await client.post(url, json=dict(data, variant_id=None))).status_code == 403
    assert (await client.post("plain/reviews", json=data)).status_code == 422
    result = await client.post(url, json=data)
    assert result.status_code == 201, result.text
    assert (await client.post(url, json=data)).status_code == 409
    check = await client.get(url + "/eligibility")
    assert check.json() == {"purchased": [sage], "reviewed": [sage]}
    assert "no-store" in check.headers["cache-control"]
    app.dependency_overrides.pop(get_current_user)
    public = (await client.get(url)).json()
    assert public["total"] == 1
    row = public["items"][0]
    assert row["variant_title"] == "Sage" and row["comment"] == "ممتاز"
    assert set(row) == {"id", "created_at", "rating", "comment", "variant_id", "variant_title"}
    assert (await client.get(url, params={"variant_id": orange})).json()["total"] == 0
    detail = (await client.get("espresso")).json()
    assert detail["rating_average"] == 4 and detail["rating_count"] == 1
    assert detail["variants"][0]["rating_count"] == 1
    assert detail["variants"][1]["rating_count"] == 0


@pytest.mark.asyncio
async def test_plain_product_and_input_integrity(shop):
    client, buyer, _, _ = shop
    app.dependency_overrides[get_current_user] = lambda: buyer
    url = "plain/reviews"
    data = {"rating": 5, "comment": "Useful for every day"}
    for bad in [
        {"rating": 0},
        {"rating": 6},
        {"rating": True},
        {"rating": 3.5},
        {"comment": " "},
        {"comment": "x" * 2001},
        {"user_id": str(uuid4())},
        {"verified": True},
    ]:
        assert (await client.post(url, json={**data, **bad})).status_code == 422
    assert (await client.post(url, json=data)).status_code == 201
    assert (await client.post(url, json=data)).status_code == 409
    assert (await client.get("plain")).json()["rating_average"] == 5


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "payment,state",
    [
        ("pending", "pending_payment"),
        ("failed", "payment_failed"),
        ("paid", "cancelled"),
        ("paid", "manual_review"),
        ("refunded", "delivered"),
    ],
)
async def test_unconfirmed_order_cannot_review(shop, postgres_sessions, payment, state):
    client, buyer, _, _ = shop
    app.dependency_overrides[get_current_user] = lambda: buyer
    async with postgres_sessions() as db:
        await db.execute(update(Order).values(payment_status=payment, status=state))
        await db.commit()
    assert (await client.get("plain/reviews/eligibility")).json()["purchased"] == []
    assert (
        await client.post("plain/reviews", json={"rating": 5, "comment": "Great"})
    ).status_code == 403
