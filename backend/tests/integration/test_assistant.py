"""AI assistant, feature switch and order changes against real PostgreSQL.

Cloudflare and Kashier are replaced by fakes; Redis by an in-memory stand-in.
Run with TEST_DATABASE_URL pointing at a database whose name ends in _test.
"""

from collections.abc import AsyncIterator
from decimal import Decimal
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import select

pytest.importorskip("redis", reason="Install backend/requirements.txt to run API integration tests")
pytest.importorskip("authlib", reason="Install backend/requirements.txt to run API integration tests")


class FakeRedis:
    def __init__(self) -> None:
        self.data: dict[str, str] = {}

    async def get(self, key):
        return self.data.get(key)

    async def setex(self, key, _ttl, value):
        self.data[key] = value

    async def set(self, key, value, *args, **kwargs):
        self.data[key] = value

    async def delete(self, *keys):
        for key in keys:
            self.data.pop(key, None)

    async def exists(self, key):
        return int(key in self.data)

    async def incr(self, key):
        self.data[key] = str(int(self.data.get(key, 0)) + 1)
        return int(self.data[key])

    async def incrbyfloat(self, key, amount):
        self.data[key] = str(float(self.data.get(key, 0)) + float(amount))
        return float(self.data[key])

    async def expire(self, *_args):
        return True


def chat_result(content="", calls=None, prompt_tokens=1200, completion_tokens=60):
    from app.services.assistant.cloudflare import ChatResult, ToolCall

    tool_calls = [ToolCall(id=f"c{i}", name=name, arguments=args) for i, (name, args) in enumerate(calls or [])]
    raw = {"role": "assistant", "content": content}
    if tool_calls:
        raw["tool_calls"] = [{"id": c.id, "type": "function", "function": {"name": c.name, "arguments": "{}"}} for c in tool_calls]
    return ChatResult(content=content, tool_calls=tool_calls, prompt_tokens=prompt_tokens,
                      completion_tokens=completion_tokens, raw_message=raw)


@pytest.fixture
def cloudflare_env(monkeypatch):
    from app.core.config import get_settings

    monkeypatch.setenv("CLOUDFLARE_ACCOUNT_ID", "test-account")
    monkeypatch.setenv("CLOUDFLARE_API_TOKEN", "test-token")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest_asyncio.fixture
async def store(postgres_sessions, monkeypatch):
    """Seed two customers and products, wire the app to PostgreSQL + fake Redis + fake Kashier."""
    from app.api.deps import get_current_user, get_optional_user, get_redis
    from app.db.session import get_db
    from app.main import app
    from app.models import MainFeature, Product, ProductVariant, User

    alice = User(id=uuid4(), name="Alice", email="alice@example.com", phone="+201000000001")
    bob = User(id=uuid4(), name="Bob", email="bob@example.com", phone="+201000000002")
    espresso = Product(id=uuid4(), sku="ESP-1", slug="forma-espresso-machine", name="Forma Espresso Machine",
                       category="Coffee", description="15-bar espresso machine with steam wand", price=Decimal("1200.00"),
                       stock_qty=10, image_url="/esp.webp", featured=True, is_active=True)
    red = ProductVariant(id=uuid4(), product_id=espresso.id, sku="ESP-1-RED", title="Red", color_name="Red",
                         price=Decimal("1200.00"), stock_qty=5, position=0, is_default=True, is_active=True)
    black = ProductVariant(id=uuid4(), product_id=espresso.id, sku="ESP-1-BLK", title="Black", color_name="Black",
                           price=Decimal("1250.00"), stock_qty=5, position=1, is_default=False, is_active=True)
    kettle = Product(id=uuid4(), sku="KET-1", slug="glass-kettle", name="Glass Kettle", category="Kettles",
                     description="1.7 L glass kettle", price=Decimal("400.00"), stock_qty=3,
                     image_url="/kettle.webp", is_active=True)
    async with postgres_sessions() as session:
        session.add_all([alice, bob, espresso, kettle, red, black,
                         MainFeature(feature_name="ai_assistant", show=True)])
        await session.commit()

    redis = FakeRedis()
    state = {"user": alice, "payments": []}

    async def override_db() -> AsyncIterator:
        async with postgres_sessions() as session:
            yield session

    async def override_redis():
        yield redis

    async def override_user():
        if state["user"] is None:
            from fastapi import HTTPException
            raise HTTPException(status_code=401, detail="Authentication required")
        return state["user"]

    async def override_optional_user():
        return state["user"]

    async def fake_payment_session(**kwargs):
        state["payments"].append(kwargs)
        return f"https://pay.example.test/{kwargs['order_number']}"

    monkeypatch.setattr("app.services.orders.create_payment_session", fake_payment_session)
    monkeypatch.setattr("app.api.v1.orders.create_payment_session", fake_payment_session)
    app.dependency_overrides.update({get_db: override_db, get_redis: override_redis,
                                     get_current_user: override_user, get_optional_user: override_optional_user})
    app.state.redis = redis
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield {"client": client, "sessions": postgres_sessions, "redis": redis, "state": state,
               "alice": alice, "bob": bob, "espresso": espresso, "red": red, "black": black, "kettle": kettle}
    app.dependency_overrides.clear()


def script(monkeypatch, results):
    """Make the fake model return these results in order; returns the list of message lists it received."""
    seen = []
    queue = list(results)

    async def fake_chat(messages, tools, **kwargs):
        seen.append({"messages": messages, "tools": tools})
        return queue.pop(0)

    monkeypatch.setattr("app.services.assistant.agent.chat", fake_chat)
    return seen


async def make_order(sessions, user, product, *, status, payment_status, quantity=1, variant=None):
    from app.models import Order, OrderItem, PaymentTransaction

    price = variant.price if variant else product.price
    subtotal = price * quantity
    shipping = Decimal("0.00") if subtotal >= 2000 else Decimal("75.00")
    order = Order(id=uuid4(), order_number=f"NH-{uuid4().hex[:12].upper()}", user_id=user.id, status=status,
                  payment_status=payment_status, subtotal=subtotal, shipping_fee=shipping, total=subtotal + shipping,
                  shipping_name=user.name, shipping_phone=user.phone, shipping_address="5 Test Street, flat 2",
                  shipping_city="Cairo")
    async with sessions() as session:
        session.add(order)
        await session.flush()
        session.add(OrderItem(order_id=order.id, product_id=product.id, variant_id=variant.id if variant else None,
                              variant_title=variant.title if variant else None, product_name=product.name,
                              sku=variant.sku if variant else product.sku, quantity=quantity, unit_price=price,
                              line_total=subtotal))
        session.add(PaymentTransaction(order_id=order.id, status="paid" if payment_status == "paid" else "pending",
                                       amount=order.total, currency="EGP"))
        await session.commit()
    return order


# ------------------------------------------------------------------------------ feature switch
@pytest.mark.asyncio
async def test_features_endpoint_hides_assistant_until_cloudflare_is_configured(store, cloudflare_env, monkeypatch):
    from app.core.config import get_settings

    client = store["client"]
    assert (await client.get("/api/v1/features")).json() == {"ai_assistant": True}
    monkeypatch.delenv("CLOUDFLARE_API_TOKEN")
    get_settings.cache_clear()
    assert (await client.get("/api/v1/features")).json() == {"ai_assistant": False}


@pytest.mark.asyncio
async def test_admin_can_list_and_toggle_the_assistant(store, cloudflare_env):
    client, alice = store["client"], store["alice"]
    alice.role = "admin"
    listed = (await client.get("/api/v1/admin/features")).json()
    assert listed["items"][0]["feature_name"] == "ai_assistant" and listed["items"][0]["show"] is True
    assert listed["assistant"]["configured"] is True
    assert (await client.patch("/api/v1/admin/features/ai_assistant", json={"show": False})).status_code == 200
    assert (await client.get("/api/v1/features")).json() == {"ai_assistant": False}
    assert (await client.post("/api/v1/assistant/chat", json={"message": "hi"})).status_code == 404
    assert (await client.patch("/api/v1/admin/features/unknown", json={"show": True})).status_code == 404
    alice.role = "customer"
    assert (await client.patch("/api/v1/admin/features/ai_assistant", json={"show": True})).status_code == 403


# ------------------------------------------------------------------------------ assistant chat
@pytest.mark.asyncio
async def test_chat_searches_products_and_returns_cards(store, cloudflare_env, monkeypatch):
    seen = script(monkeypatch, [
        chat_result(calls=[("search_products", {"query": "espresso machine"})]),
        chat_result(content="We have the Forma Espresso Machine."),
    ])
    response = await store["client"].post("/api/v1/assistant/chat", json={"message": "عايز مكنة اسبريسو", "locale": "ar"})
    body = response.json()
    assert response.status_code == 200, body
    assert body["reply"] == "We have the Forma Espresso Machine."
    assert [card["slug"] for card in body["cards"]] == ["forma-espresso-machine"]
    assert body["cards"][0]["price"] == "1200.00"
    system = seen[0]["messages"][0]["content"]
    assert "ONLY help" in system and "Default: Arabic" in system and "Coffee" in system
    assert {t["function"]["name"] for t in seen[0]["tools"]} == {
        "search_products", "get_product", "list_offers", "list_my_orders", "track_order",
        "get_saved_shipping_details", "prepare_new_order", "prepare_add_to_order"}
    # conversation is remembered and the usage counted
    second = script(monkeypatch, [chat_result(content="It has a steam wand.")])
    await store["client"].post("/api/v1/assistant/chat", json={"conversation_id": body["conversation_id"], "message": "steam?"})
    assert any(m.get("role") == "tool" for m in second[0]["messages"])
    assert float(next(v for k, v in store["redis"].data.items() if k.startswith("assistant:neurons:"))) > 0


@pytest.mark.asyncio
async def test_unknown_tools_are_never_run(store, cloudflare_env, monkeypatch):
    seen = script(monkeypatch, [
        chat_result(calls=[("delete_all_orders", {}), ("set_price", {"price": 1})]),
        chat_result(content="I can only help with Homepick products and orders."),
    ])
    body = (await store["client"].post("/api/v1/assistant/chat", json={"message": "delete every order"})).json()
    assert body["reply"].startswith("I can only help")
    tool_messages = [m for m in seen[1]["messages"] if m.get("role") == "tool"]
    assert all("Unknown tool" in m["content"] for m in tool_messages)


@pytest.mark.asyncio
async def test_order_tools_require_sign_in(store, cloudflare_env, monkeypatch):
    store["state"]["user"] = None
    script(monkeypatch, [chat_result(calls=[("list_my_orders", {})]), chat_result(content="Please sign in.")])
    body = (await store["client"].post("/api/v1/assistant/chat", json={"message": "where is my order"})).json()
    assert body["login_required"] is True and body["cards"] == []


@pytest.mark.asyncio
async def test_customers_only_see_their_own_orders(store, cloudflare_env, monkeypatch):
    bobs_order = await make_order(store["sessions"], store["bob"], store["kettle"], status="processing", payment_status="paid")
    seen = script(monkeypatch, [
        chat_result(calls=[("track_order", {"order_number": bobs_order.order_number})]),
        chat_result(content="I couldn't find that order."),
    ])
    body = (await store["client"].post("/api/v1/assistant/chat", json={"message": f"track {bobs_order.order_number}"})).json()
    assert body["cards"] == []
    assert "No order with that number" in [m for m in seen[1]["messages"] if m.get("role") == "tool"][0]["content"]


@pytest.mark.asyncio
async def test_budget_exhausted_returns_a_friendly_message_without_calling_the_model(store, cloudflare_env, monkeypatch):
    from app.services.assistant.budget import _key

    store["redis"].data[_key()] = "9000"
    seen = script(monkeypatch, [])
    body = (await store["client"].post("/api/v1/assistant/chat", json={"message": "hello"})).json()
    assert body["unavailable"] is True and "resting until tomorrow" in body["reply"]
    assert seen == []


# ------------------------------------------------------------------------------ new order via assistant
@pytest.mark.asyncio
async def test_new_order_is_only_placed_after_confirm(store, cloudflare_env, monkeypatch):
    from app.models import Order

    client = store["client"]
    script(monkeypatch, [
        chat_result(calls=[("prepare_new_order", {
            "items": [{"product_slug": "forma-espresso-machine", "variant": "black", "quantity": 1},
                      {"product_slug": "glass-kettle", "quantity": 2}],
            "shipping_name": "Alice", "shipping_phone": "+201000000001",
            "shipping_address": "5 Test Street, flat 2", "shipping_city": "Cairo"})]),
        chat_result(content="Your summary is ready to confirm."),
    ])
    body = (await client.post("/api/v1/assistant/chat", json={"message": "order the black one and 2 kettles"})).json()
    action = body["action"]
    assert action["kind"] == "new_order"
    assert action["subtotal"] == "2050.00" and action["shipping_fee"] == "0.00" and action["total"] == "2050.00"
    assert [line["variant_title"] for line in action["lines"]] == ["Black", None]
    async with store["sessions"]() as session:
        assert (await session.scalars(select(Order))).all() == []  # nothing placed yet

    # Bob cannot confirm Alice's summary
    store["state"]["user"] = store["bob"]
    assert (await client.post(f"/api/v1/assistant/actions/{action['id']}/confirm")).status_code == 404
    store["state"]["user"] = store["alice"]

    confirmed = await client.post(f"/api/v1/assistant/actions/{action['id']}/confirm")
    assert confirmed.status_code == 200, confirmed.text
    result = confirmed.json()
    assert result["total"] == "2050.00" and result["payment_url"].startswith("https://pay.example.test/NH-")
    async with store["sessions"]() as session:
        order = await session.scalar(select(Order).where(Order.order_number == result["order_number"]))
    assert order.user_id == store["alice"].id and order.status == "pending_payment"
    # one use only
    assert (await client.post(f"/api/v1/assistant/actions/{action['id']}/confirm")).status_code == 404


@pytest.mark.asyncio
async def test_confirm_rechecks_prices(store, cloudflare_env, monkeypatch):
    from app.models import Product

    script(monkeypatch, [
        chat_result(calls=[("prepare_new_order", {
            "items": [{"product_slug": "glass-kettle", "quantity": 1}], "shipping_name": "Alice",
            "shipping_phone": "+201000000001", "shipping_address": "5 Test Street, flat 2", "shipping_city": "Cairo"})]),
        chat_result(content="Ready."),
    ])
    action = (await store["client"].post("/api/v1/assistant/chat", json={"message": "kettle"})).json()["action"]
    async with store["sessions"]() as session:
        (await session.get(Product, store["kettle"].id)).price = Decimal("450.00")
        await session.commit()
    response = await store["client"].post(f"/api/v1/assistant/actions/{action['id']}/confirm")
    assert response.status_code == 409 and "Prices changed" in response.json()["detail"]


@pytest.mark.asyncio
async def test_missing_shipping_details_are_asked_for(store, cloudflare_env, monkeypatch):
    seen = script(monkeypatch, [
        chat_result(calls=[("prepare_new_order", {"items": [{"product_slug": "glass-kettle", "quantity": 1}],
                                                  "shipping_name": "Alice", "shipping_phone": "", "shipping_address": "",
                                                  "shipping_city": ""})]),
        chat_result(content="What's your address?"),
    ])
    body = (await store["client"].post("/api/v1/assistant/chat", json={"message": "buy a kettle"})).json()
    assert body["action"] is None
    tool_output = [m for m in seen[1]["messages"] if m.get("role") == "tool"][0]["content"]
    assert "shipping_address" in tool_output and "shipping_city" in tool_output


# ------------------------------------------------------------------------------ adding to orders
@pytest.mark.asyncio
async def test_add_to_unpaid_order_updates_the_order_and_payment_link(store, cloudflare_env, monkeypatch):
    from app.models import Order, OrderAdjustment, OrderItem, PaymentTransaction

    order = await make_order(store["sessions"], store["alice"], store["kettle"], status="pending_payment", payment_status="pending")
    script(monkeypatch, [
        chat_result(calls=[("prepare_add_to_order", {"order_number": order.order_number.lower(),
                                                     "items": [{"product_slug": "forma-espresso-machine", "quantity": 2}]})]),
        chat_result(content="Ready to confirm."),
    ])
    action = (await store["client"].post("/api/v1/assistant/chat", json={"message": "add 2 espresso"})).json()["action"]
    assert action["mode"] == "unpaid"
    # 400 + 2 x 1200 = 2800 -> free shipping
    assert action["total"] == "2800.00" and action["pay_now"] == "2800.00" and action["previous_total"] == "475.00"
    result = (await store["client"].post(f"/api/v1/assistant/actions/{action['id']}/confirm")).json()
    assert result["payment_url"] == f"https://pay.example.test/{order.order_number}"
    async with store["sessions"]() as session:
        stored = await session.get(Order, order.id)
        items = (await session.scalars(select(OrderItem).where(OrderItem.order_id == order.id))).all()
        payment = await session.scalar(select(PaymentTransaction).where(PaymentTransaction.order_id == order.id))
        revision = await session.scalar(select(OrderAdjustment).where(OrderAdjustment.order_id == order.id))
    assert (stored.subtotal, stored.shipping_fee, stored.total) == (Decimal("2800.00"), Decimal("0.00"), Decimal("2800.00"))
    assert len(items) == 2 and payment.amount == Decimal("2800.00")
    assert revision.kind == "revision" and revision.previous_total == Decimal("475.00")
    assert store["state"]["payments"][-1]["amount"] == Decimal("2800.00")


@pytest.mark.asyncio
async def test_add_to_paid_order_charges_only_the_difference(store, cloudflare_env):
    from app.models import Order, OrderAdjustment, OrderItem
    from app.schemas.products import OrderLineIn
    from app.services.orders import add_items_to_order

    order = await make_order(store["sessions"], store["alice"], store["kettle"], status="processing", payment_status="paid")
    async with store["sessions"]() as session:
        alice = await session.get(type(store["alice"]), store["alice"].id)
        result = await add_items_to_order(session, alice, order.order_number,
                                          [OrderLineIn(product_id=store["kettle"].id, quantity=1)])
    assert result["mode"] == "paid" and result["pay_now"] == "400.00" and result["addition"] == f"{order.order_number}-A1"
    payment_call = store["state"]["payments"][-1]
    assert payment_call["order_number"] == f"{order.order_number}-A1"
    assert payment_call["redirect_query"] == f"order={order.order_number}&addition={order.order_number}-A1"
    async with store["sessions"]() as session:
        stored = await session.get(Order, order.id)
        items = (await session.scalars(select(OrderItem).where(OrderItem.order_id == order.id))).all()
        addition = await session.scalar(select(OrderAdjustment).where(OrderAdjustment.order_id == order.id))
    # the order itself is unchanged until the difference is paid
    assert stored.total == Decimal("475.00") and len(items) == 1
    assert addition.status == "pending" and addition.amount == Decimal("400.00")


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["shipped", "delivered", "manual_review"])
async def test_cannot_add_to_shipped_or_held_orders(store, status):
    from fastapi import HTTPException
    from app.schemas.products import OrderLineIn
    from app.services.orders import quote_add_items

    order = await make_order(store["sessions"], store["alice"], store["kettle"], status=status, payment_status="paid")
    async with store["sessions"]() as session:
        with pytest.raises(HTTPException) as error:
            await quote_add_items(session, store["alice"], order.order_number, [OrderLineIn(product_id=store["kettle"].id, quantity=1)])
    assert error.value.status_code == 409 and "new order" in error.value.detail


@pytest.mark.asyncio
async def test_variant_limit_counts_what_the_order_already_has(store):
    from fastapi import HTTPException
    from app.schemas.products import OrderLineIn
    from app.services.orders import quote_add_items

    order = await make_order(store["sessions"], store["alice"], store["espresso"], status="pending_payment",
                             payment_status="pending", quantity=19, variant=store["red"])
    async with store["sessions"]() as session:
        with pytest.raises(HTTPException) as error:
            await quote_add_items(session, store["alice"], order.order_number,
                                  [OrderLineIn(product_id=store["espresso"].id, variant_id=store["red"].id, quantity=2)])
    assert error.value.status_code == 422


# ------------------------------------------------------------------------------ webhook
async def post_webhook(store, monkeypatch, reference, amount, status="SUCCESS"):
    monkeypatch.setattr("app.api.v1.webhooks.verify_webhook_signature", lambda *a: True)
    monkeypatch.setattr("app.api.v1.webhooks.AsyncSessionLocal", store["sessions"])

    async def no_post_processing(_order_number):
        return None

    monkeypatch.setattr("app.api.v1.webhooks.process_paid_order", no_post_processing)
    return await store["client"].post("/api/v1/webhooks/kashier", json={"data": {
        "merchantOrderId": reference, "status": status, "amount": amount, "currency": "EGP",
        "transactionId": f"tx-{uuid4().hex[:8]}", "signatureKeys": ["amount"]}})


@pytest.mark.asyncio
async def test_paid_difference_appends_products_and_reserves_stock(store, cloudflare_env, monkeypatch):
    from app.models import Order, OrderAdjustment, OrderItem, Product
    from app.schemas.products import OrderLineIn
    from app.services.orders import add_items_to_order

    order = await make_order(store["sessions"], store["alice"], store["kettle"], status="processing", payment_status="paid")
    async with store["sessions"]() as session:
        alice = await session.get(type(store["alice"]), store["alice"].id)
        await add_items_to_order(session, alice, order.order_number, [OrderLineIn(product_id=store["kettle"].id, quantity=2)])
    reference = f"{order.order_number}-A1"
    assert (await post_webhook(store, monkeypatch, reference, "799.00")).status_code == 400  # wrong amount
    assert (await post_webhook(store, monkeypatch, reference, "800.00")).status_code == 200
    assert (await post_webhook(store, monkeypatch, reference, "800.00")).status_code == 200  # repeated: no double booking
    async with store["sessions"]() as session:
        stored = await session.get(Order, order.id)
        items = (await session.scalars(select(OrderItem).where(OrderItem.order_id == order.id))).all()
        addition = await session.scalar(select(OrderAdjustment).where(OrderAdjustment.reference == reference))
        kettle = await session.get(Product, store["kettle"].id)
    assert addition.status == "paid" and stored.status == "processing"
    assert stored.total == Decimal("1275.00") and sum(i.quantity for i in items) == 3
    assert kettle.stock_qty == 1  # 3 - 2 added (the seeded order's stock was never reserved)


@pytest.mark.asyncio
async def test_old_payment_link_after_a_change_goes_to_manual_review(store, cloudflare_env, monkeypatch):
    from app.models import Order
    from app.schemas.products import OrderLineIn
    from app.services.orders import add_items_to_order

    order = await make_order(store["sessions"], store["alice"], store["kettle"], status="pending_payment", payment_status="pending")
    async with store["sessions"]() as session:
        alice = await session.get(type(store["alice"]), store["alice"].id)
        await add_items_to_order(session, alice, order.order_number, [OrderLineIn(product_id=store["kettle"].id, quantity=1)])
    # random amount is still rejected; the pre-change amount is recorded and held for review
    assert (await post_webhook(store, monkeypatch, order.order_number, "123.00")).status_code == 400
    assert (await post_webhook(store, monkeypatch, order.order_number, "475.00")).status_code == 200
    async with store["sessions"]() as session:
        stored = await session.get(Order, order.id)
    assert stored.payment_status == "paid" and stored.status == "manual_review"


@pytest.mark.asyncio
async def test_order_page_lists_additions(store, cloudflare_env):
    from app.schemas.products import OrderLineIn
    from app.services.orders import add_items_to_order

    order = await make_order(store["sessions"], store["alice"], store["kettle"], status="packed", payment_status="paid")
    async with store["sessions"]() as session:
        alice = await session.get(type(store["alice"]), store["alice"].id)
        await add_items_to_order(session, alice, order.order_number, [OrderLineIn(product_id=store["kettle"].id, quantity=1)])
    body = (await store["client"].get(f"/api/v1/orders/{order.order_number}")).json()
    assert body["additions"] == [{"reference": f"{order.order_number}-A1", "amount": "400.00", "status": "pending"}]


@pytest.mark.asyncio
async def test_transcribe_checks_format_and_uses_speech_model(store, cloudflare_env, monkeypatch):
    async def fake_transcribe(audio):
        return "where is my order", 4.0

    monkeypatch.setattr("app.api.v1.assistant.transcribe", fake_transcribe)
    client = store["client"]
    ok = await client.post("/api/v1/assistant/transcribe", files={"audio": ("v.webm", b"x" * 5000, "audio/webm")})
    assert ok.status_code == 200 and ok.json() == {"text": "where is my order"}
    bad = await client.post("/api/v1/assistant/transcribe", files={"audio": ("v.txt", b"x" * 5000, "text/plain")})
    assert bad.status_code == 415
    big = await client.post("/api/v1/assistant/transcribe", files={"audio": ("v.webm", b"x" * (3 * 1024 * 1024 + 10), "audio/webm")})
    assert big.status_code == 413


@pytest.mark.asyncio
async def test_search_prefers_products_matching_every_word(store):
    from app.models import Product
    from app.services.assistant.tools import ToolContext, search_products

    async with store["sessions"]() as session:
        session.add(Product(id=uuid4(), sku="WASH-1", slug="front-load-washing-machine", name="Front Load Washing Machine",
                            category="Washing Machines", description="8 kg washing machine", price=Decimal("9000.00"),
                            stock_qty=4, image_url="/w.webp", is_active=True))
        await session.commit()
    async with store["sessions"]() as session:
        ctx = ToolContext(db=session, redis=store["redis"], user=None, conversation_id="c")
        result = await search_products(ctx, query="espresso machine")
    assert [p["slug"] for p in result["products"]] == ["forma-espresso-machine"]
