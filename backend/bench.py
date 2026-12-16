"""Compare identical Python and compiled source on validated objects, excluding I/O."""
from statistics import median
from timeit import repeat
from uuid import UUID

from app.models import ProductVariant
from app.schemas.products import OrderLineIn
from app.services import commerce
from app.services.accelerator import COMPILED, engine

if not COMPILED:
    raise SystemExit("Compile first with python setup.py build_ext --inplace")
lines = [OrderLineIn(product_id=UUID(int=i % 15), quantity=2) for i in range(30)]
variants = [ProductVariant(id=UUID(int=i), product_id=UUID(int=i // 4),
                           is_default=i % 4 == 0, is_active=i % 4 == 3) for i in range(60)]
for name, data in [('aggregate_lines', lines), ('variant_index', variants), ('has_active', variants[:4])]:
    py, native = (getattr(module, name) for module in (commerce, engine))
    assert py(data) == native(data)
    times = [median(repeat(lambda: fn(data), number=10000, repeat=7)) * 100 for fn in (py, native)]
    print(f'{name:18} Python {times[0]:.3f} µs   Cython {times[1]:.3f} µs   {times[0]/times[1]:.2f}x')
