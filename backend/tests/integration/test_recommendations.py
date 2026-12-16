from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest_asyncio

from app.db.session import get_db
from app.main import app
from app.models import Product, ProductEvent


@pytest_asyncio.fixture
async def catalog(postgres_sessions):
    async with postgres_sessions() as db:
        products = [
            Product(
                sku=name,
                name=name,
                slug=name,
                price=100 + i,
                category="Coffee" if i < 3 else "Laundry",
                is_active=name != "old",
            )
            for i, name in enumerate(["forma", "pico", "linea", "washer", "dryer", "old"])
        ]
        db.add_all(products)
        await db.commit()

        async def session():
            yield db

        app.dependency_overrides[get_db] = session
        try:
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app), base_url="http://test/api/v1/products/"
            ) as client:
                yield client, db, {p.name: p.id for p in products}
        finally:
            app.dependency_overrides.pop(get_db, None)


async def test_history_and_personalization(catalog):
    client, _, ids = catalog
    recent = [str(ids[name]) for name in ["washer", "old", "washer", "forma"]]
    recent.append(str(uuid4()))
    history = await client.post("history", json={"ids": recent})
    assert history.headers["cache-control"] == "private, no-store"
    assert [p["name"] for p in history.json()] == ["washer", "forma"]
    fresh = (await client.post("forma/recommendations", json={})).json()
    assert fresh["fallback"] and fresh["related"][0]["name"] == "pico"
    result = await client.post("forma/recommendations", json={"ids": recent})
    assert result.headers["cache-control"] == "private, no-store"
    assert result.json()["related"][0]["name"] == "dryer"
    for row in ("related", "also_viewed"):
        names = [p["name"] for p in result.json()[row]]
        assert len(names) == len(set(names)) == 4
        assert not {"old", "forma"}.intersection(names)
    assert (await client.post("old/recommendations", json={})).status_code == 404
    assert (await client.post("forma/recommendations", json={"ids": recent * 3})).status_code == 422


async def test_count_distinct_recent_browsers_and_ignore_non_views(catalog):
    client, db, ids = catalog
    for key, names in [
        ("session-alice", ["forma", "pico", "linea", "old", "washer", "dryer"]),
        ("session-bruno", ["forma", "pico", "linea", "old", "dryer"]),
        ("session-clara", ["forma", "linea", "old"]),
        ("session-diego", ["washer", "pico"]),
        (None, ["forma", "washer", "dryer"]),
    ]:
        db.add_all(
            [ProductEvent(session_key=key, product_id=ids[n], event_type="view") for n in names]
        )
    db.add_all(
        [
            ProductEvent(session_key="session-alice", product_id=ids["washer"], event_type="view"),
            ProductEvent(session_key="session-alice", product_id=ids["pico"], event_type="view"),
            ProductEvent(
                session_key="session-bruno", product_id=ids["washer"], event_type="add_to_cart"
            ),
            ProductEvent(
                session_key="session-clara",
                product_id=ids["washer"],
                event_type="view",
                created_at=datetime.now(UTC) - timedelta(days=100),
            ),
            ProductEvent(session_key="session-bruno", product_id=ids["dryer"], event_type="view"),
        ]
    )
    await db.commit()
    result = await client.post("forma/recommendations", json={})
    assert not result.json()["fallback"]
    names = [p["name"] for p in result.json()["also_viewed"]]
    assert names[0] == "linea" and set(names) == {"pico", "linea", "dryer"}
    assert "session-" not in result.text
