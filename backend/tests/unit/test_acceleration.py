from uuid import UUID

import pytest

from app.models import ProductVariant
from app.schemas.products import OrderLineIn
from app.services import commerce
from app.services.accelerator import engine


@pytest.mark.parametrize("impl", [commerce, engine])
def test_merge_boundary_and_distinct_variants(impl):
    pid, vid = UUID(int=1), UUID(int=2)
    line = OrderLineIn(product_id=pid, quantity=10)
    other = OrderLineIn(product_id=pid, variant_id=vid, quantity=1)
    assert impl.aggregate_lines([line, other, line]) == {(pid, None): 20, (pid, vid): 1}
    with pytest.raises(ValueError, match="cannot exceed 20"):
        impl.aggregate_lines([line] * 3)


@pytest.mark.parametrize("impl", [commerce, engine])
def test_variant_selection(impl):
    assert not impl.has_active([])
    assert impl.variant_index([]) == ({}, {})
    rows = [ProductVariant(id=UUID(int=i), product_id=UUID(int=i // 2),
                           is_active=i > 0, is_default=i == 1) for i in range(4)]
    assert not impl.has_active(rows[:1])
    assert impl.has_active(rows)
    by_id, defaults = impl.variant_index(rows)
    assert by_id == {v.id: v for v in rows}
    assert defaults == {UUID(int=0): rows[1], UUID(int=1): rows[2]}
