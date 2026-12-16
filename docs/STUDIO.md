# Nova Home web release • December 2026

## Interactive product display

The first default campaign uses a locally hosted WebP image. Selecting an appliance or opening the viewer loads the Three.js module separately. The scene uses physical materials, studio lighting, and separate geometry for doors, handles, controls and other details. Drag, pinch, scroll or use the keyboard arrow keys and reset control. Escape closes the native dialog. Rendering happens when the view changes. On devices without WebGL, the viewer displays a photo.

Each of the 33 seed products maps to one of 12 illustrative Three.js designs. The dialog only receives the current product and its active variants. Changing a finish updates the material in place and preserves zoom and rotation. Differences such as burner fuel, electrical power and bundle contents share geometry. The price and stock come from the chosen option. Use approved assets and specifications before a commercial launch. Products with no matching model retain their media gallery.

The seed and demo share the same fixture. Edit `backend/app/catalog.json`, copy it to `frontend/app/utils/catalog.json`, then run the frontend tests. Fixture tests check SKU uniqueness, stock totals, variant defaults, local images and consistency between the two copies. The sample program adds missing records and leaves existing prices, inventory and variant edits intact. To change an existing product, use the administrator interface. The `kind` field selects geometry in `frontend/app/three/appliances.ts` through `frontend/app/utils/models.ts`. Product names, descriptions and option values appear in the language supplied by the merchant.

## Product comparison

The storefront stores slugs and selected variant IDs under `nova-compare-v2` in browser local storage. It loads current product details from the API when opening the comparison page and resolves the default option if a previous variant no longer exists. Each product occupies one column. On smaller screens scroll horizontally to see more choices. The specification labels remain visible. Add or remove items, search for a product, filter to differences or clear the table. The same selection is shared between English and Arabic on the device.

Existing custom campaigns remain editable. The storefront recognizes the original seed campaigns by their bilingual text, image, badge and destination. This lets existing development stores display the new artwork without resetting the database. Changing that record replaces the default campaign. The saved list and cart persist on the shopper's device. Saved products are reloaded from the catalog by slug. Production does not substitute samples for missing results.

## Cython

The order and catalog routes select a compiled extension at process start. Both implementations come from `backend/app/services/commerce.py`. The Python source remains usable when the native module cannot load. PostgreSQL, Redis, payment processing, Pydantic validation and Decimal money arithmetic retain their original responsibilities. The accelerator needs no schema changes. Reviews require migration `0004_verified_reviews`.

Build on the target machine with CPython 3.12, Python headers and a C compiler. Docker installs these dependencies. Rebuild the extension and restart workers after changing the source.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt -r requirements-build.txt
python setup.py build_ext --inplace
python -c "from app.services.accelerator import COMPILED; assert COMPILED"
python bench.py
```

Set `NOVA_DISABLE_CYTHON=1` before process startup for the Python path. In Compose, run `docker compose -f docker-compose.dev.yml exec api python bench.py` to measure inside the container.

### Measurements

Local CPython 3.12.16, Linux x86-64, GCC and Cython 3.3.2. Each figure is the median of seven batches of 10,000 calls on the same validated objects. The benchmark checks result equality before timing.

| Function and input | Python | Cython | Speed ratio |
| --- | ---: | ---: | ---: |
| Combine 30 checkout lines | 7.994 µs | 7.274 µs | 1.10× |
| Index 60 variants | 34.794 µs | 32.027 µs | 1.09× |
| Find an active variant among four | 0.592 µs | 0.461 µs | 1.28× |

These are small CPU savings per call. They exclude network, database and cache latency. No end-to-end speedup is claimed.

## Verification

- Nuxt 4.7.1 built and served with Bun 1.4.5. Frozen dependency installation, type checking and 33 Vitest tests passed.
- All 38 Playwright scenarios passed in Chromium. Tests cover navigation, Arabic layout, 3D rendering and controls, hover magnification, touch zoom, keyboard and pointer variant previews, photo fallback, cart, saved items, product comparison, variant links, previously viewed labels across tabs and languages, review filters, independent recommendation rows, history controls, Arabic swiping and mocked dashboard flows.
- 66 tests passed with the native extension and 66 passed with the Python fallback, including PostgreSQL integration tests. Ruff passed.
- A three-browser test ran with the Nuxt server, FastAPI, Redis and PostgreSQL. The first browser saw the similar picks fallback. Two isolated browsers viewed the same washing machine and espresso machine. The third browser opened the espresso machine and saw the washing machine in the second row.
- A browser test against the full local stack used a simulated paid order. It checked buyer access, a submitted four-star review, persistence across reloads, duplicate prevention and public read-only access.
- An additional run used local PostgreSQL 16.2, Redis, Alembic migrations, FastAPI and the Bun server together. Both language routes rendered, the catalog returned 33 unique products across two pages, all 59 variants were available and the server returned WebP media for every product and option. Repeated seeding retained these counts.
- The environment blocked Unix sockets. The development launcher served the compiled snapshot. Live hot reload, Docker Compose execution, the PostgreSQL 17 container, OAuth providers, WhatsApp and real payment transactions were not exercised. The production build reports a size warning for the on-demand 3D module.
- The hosted private preview uses a static Nuxt export with sample inventory and local cart, comparison and saved items. Review submission, authentication, admin operations and payment require the full project and appropriate credentials.
