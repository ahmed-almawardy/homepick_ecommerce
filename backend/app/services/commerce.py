"""Single source for the optional Cython extension and its Python fallback.

Inputs are validated Pydantic lines or loaded SQLAlchemy relationships.
All money operations remain in the original Decimal checkout code.
"""


def aggregate_lines(lines):
    quantities = {}
    for line in lines:
        key = (line.product_id, line.variant_id)
        total = quantities.get(key, 0) + line.quantity
        if total > 20:
            raise ValueError("A product variant quantity cannot exceed 20 per order")
        quantities[key] = total
    return quantities


def has_active(variants):
    for variant in variants:
        if variant.is_active:
            return True
    return False


def variant_index(variants):
    by_id = {}
    defaults = {}
    for variant in variants:
        by_id[variant.id] = variant
        product_id = variant.product_id
        if variant.is_default or product_id not in defaults:
            defaults[product_id] = variant
    return by_id, defaults
