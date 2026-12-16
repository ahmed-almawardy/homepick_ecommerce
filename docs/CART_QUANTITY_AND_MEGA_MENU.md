# Cart card controls and mega-menu imagery

## Product-card cart interaction

- A successful `useCart().add()` changes the product card from its Add to Cart action to an inline quantity control.
- The card shows the quantity currently in the cart. Plus and minus actions update the matching cart line; the remove action deletes that exact line.
- Products with variants show one quantity row per selected variant. The variant key is `productId::variantId`, so different colours/options cannot be merged accidentally.
- The card briefly displays an “Added to cart” confirmation and pulses. The header cart icon and count animate on add, update and remove.
- Quantity is capped by both the global per-line limit and the product/variant stock value. A no-op update at the stock limit does not trigger a false cart animation.
- Reduced-motion preferences disable the decorative transitions and keyframe animations.

The persistent cart remains in `localStorage` under `nova-home-cart`; no server-side cart schema change is required for these UI controls.

## Mega-menu group imagery

Every configured `MenuGroup` in `app/composables/storeNavigation.ts` has:

- `image`: a local path under `/images/menu/`.
- `description`: a translation key under `menuDescription`.

English and Arabic descriptions live in `app/locales/en.json` and `app/locales/ar.json`. The image assets are locally bundled WebP category thumbnails, so the menu does not depend on third-party image URLs. To replace a thumbnail, keep the same filename and upload a licensed product/category photo, or update the `image` field and ensure the new file exists in `frontend/public`.

## Automated coverage

- `tests/unit/cartCore.test.ts` checks merging, variant separation, stock caps, increment/decrement and remove behavior.
- `tests/unit/storeNavigation.test.ts` checks that all 24 menu groups have translated descriptions and a real local image asset in both locales.
- `tests/e2e/storefront-flow.spec.ts` checks add animation feedback and product-card quantity/remove controls.
- `tests/e2e/storefront-ui.spec.ts` checks that the small-appliance menu renders its 10 group thumbnails and descriptions.
