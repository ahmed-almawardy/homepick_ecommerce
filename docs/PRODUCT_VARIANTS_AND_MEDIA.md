# Product galleries, variants and marketplace-style product details

## Overview

The storefront product page uses a marketplace-style layout inspired by the supplied reference: a vertical media rail, large active media, product identity and pricing, selectable options, a purchase panel, and a product-description/specifications section.

A catalog product is the shared product identity. A `ProductVariant` is a purchasable option with its own SKU, price, stock and optional media/specification overrides. Examples include gas type, colour, capacity, size or finish.

## Inspecting a product

The cursor lens follows the visible image and accounts for its proportions and letterboxing. The side panel opens to the right in English and to the left in Arabic. On narrow screens, tap for a full view with zoom and panning. Only images use the lens. Product videos keep their playback controls.

The option tiles use the variant image, the first image in its media list or the shared product photo, in that order. Options with the same photo retain their titles so buyers can tell them apart. Use distinct, high-resolution photos for different finishes. The magnifier uses the original asset and cannot recover details missing from a low-resolution source.

Hover and keyboard focus change the photo and option label temporarily. Clicking an available tile updates the active variant. The selected price, quantity, comparison, URL and cart stay unchanged while previewing.

## Data model

### Product-level gallery

`products.images` is a JSON array of shared media objects:

```json
[
  {
    "type": "image",
    "url": "/media/cooker-front.webp",
    "alt": "Front view of the cooker",
    "sort_order": 0
  },
  {
    "type": "image",
    "url": "/media/cooker-open-oven.webp",
    "alt": "Oven interior",
    "sort_order": 1
  }
]
```

The first useful image is also kept in `products.image_url` for product cards and backwards compatibility. Shared gallery images remain available for all variants.

### Variant-specific options and media

Each row in `product_variants` stores:

- `sku`: globally unique stock-keeping unit.
- `title`: customer-facing option name.
- `color_name` and `color_hex`: visible colour label and swatch.
- `price`, `compare_at_price` and `stock_qty`.
- `description`: optional description for this selected option.
- `attributes`: JSON object for option-specific specifications.
- `media`: ordered images and videos for this option.
- `image_url`: primary option image.
- `position`, `is_default` and `is_active`.

Example `media`:

```json
[
  { "type": "image", "url": "/media/cooker-lpg-front.webp", "alt": "LPG cooker front", "sort_order": 0 },
  { "type": "image", "url": "/media/cooker-lpg-side.webp", "alt": "LPG cooker side", "sort_order": 1 },
  { "type": "video", "url": "/media/cooker-lpg-demo.mp4", "alt": "LPG cooker demo", "sort_order": 2 }
]
```

The detail page combines selected-variant media first and shared product media after it, removes duplicate URLs and promotes the selected variant's primary image. When the customer changes the variant, the price, previous price, stock/quantity limit, SKU, colour, description, specifications and gallery all update together. The selected variant ID is also reflected in the page query string.

## Admin workflow

1. Sign in with an administrator account and open **Admin → Products**.
2. Create or edit the shared product identity: name, brand, category, URL slug and general description.
3. Upload multiple shared product photos. JPEG, PNG and WebP are accepted; maximum 10 MB per image.
4. Add one or more variants. Each variant has its own SKU, option title, colour, selling/compare price, stock, description and `Name=Value` specifications.
5. Upload multiple images and MP4/WebM videos to that variant, or add a hosted HTTP(S)/same-origin video URL.
6. Choose the default option and save. The API ensures one active default option and recalculates aggregate product stock and base price from the active variants.

Variant video uploads are limited to 50 MB per file. The supplied Nginx configuration allows 60 MB request bodies so those uploads are not rejected by the reverse proxy before reaching FastAPI. The API checks file signatures (MP4 `ftyp` or WebM EBML magic bytes) rather than trusting the browser's MIME type. Images are similarly checked by the existing raster-image detector.

## API contract

Public catalogue endpoints:

- `GET /api/v1/products` returns product cards, including `has_variants`.
- `GET /api/v1/products/{slug}` returns shared product images and active variant details/media.

Admin endpoints (administrator role required):

- `GET /api/v1/admin/products`
- `POST /api/v1/admin/products`
- `PATCH /api/v1/admin/products/{product_id}`
- `DELETE /api/v1/admin/products/{product_id}` (archive)
- `POST /api/v1/admin/products/{product_id}/variants`
- `PATCH /api/v1/admin/products/{product_id}/variants/{variant_id}`
- `DELETE /api/v1/admin/products/{product_id}/variants/{variant_id}` (archive)
- `POST /api/v1/admin/media` (raster images)
- `POST /api/v1/admin/media/video` (MP4/WebM videos)

Checkout sends `product_id`, `variant_id` and quantity. The API obtains current price and stock from PostgreSQL; it does not trust the browser's cart price. Order items store a snapshot of the selected option's title, SKU and attributes, so later catalog edits do not rewrite historical orders. When Kashier confirms payment through a valid webhook, stock is decremented from the selected variant and the product's aggregate stock.

Existing clients that omit `variant_id` are mapped to the active default variant for backwards compatibility.

## Migration and demo data

The migration `0003_product_variants_media` follows `0002_admin_analytics`. The API container's configured startup command runs Alembic migrations. For manual execution from `backend/`:

```bash
PYTHONPATH=. alembic upgrade head
```

The seed command creates a small LPG / Natural Gas example for the untouched demo cooker. It does not overwrite administrator-managed variants or modified product price/stock. Both demo options share the current generic demo cooker photo; upload the supplier's actual images for each option from Admin → Products.

## Testing

Backend unit tests include the model/schema contract, safe media URL validation, multiple image/video gallery validation, and the checkout variant identifier. Frontend unit tests cover selected-variant resolution, shared and variant media composition, quantity caps and separate cart lines for different variants.

Run:

```bash
cd backend
PYTHONPATH=. pytest -q tests/unit

cd ../frontend
bun run test:unit
bun run typecheck
bun run build
bun run test:e2e
```

The automated test commands above should be run in the full Docker/CI environment with the declared dependencies installed. A passing unit suite does not replace PostgreSQL integration, browser, provider or real-payment sandbox tests.
