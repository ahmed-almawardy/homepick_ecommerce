from decimal import Decimal

from app.seed import PRODUCTS, seed_variants


def test_seeds_have_unique_identifiers_and_consistent_inventory():
    assert len(PRODUCTS) >= 30
    assert len({p["slug"] for p in PRODUCTS}) == len(PRODUCTS)
    skus = set()
    for product in PRODUCTS:
        assert product["sku"] not in skus
        skus.add(product["sku"])
        variants = list(seed_variants(product["variants"]))
        if not variants:
            continue
        assert len(variants) >= 2
        assert sum(v.is_default for v in variants) == 1
        assert sum(v.stock_qty for v in variants) == product["stock_qty"]
        assert variants[0].price == Decimal(product["price"])
        for v in variants:
            assert v.sku not in skus
            skus.add(v.sku)
            assert v.price > 0 and v.stock_qty >= 0
            assert v.media[0]["url"] == v.image_url
            assert v.attributes and v.is_active
