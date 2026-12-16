# Storefront update — cart motion and mega-menu category cards

## Delivered behavior

1. Successful add-to-cart from a product card animates the card, displays a short confirmation, animates the header cart icon/count, and replaces the add button with a quantity stepper.
2. Product cards show their currently selected quantity. Decrease, increase and remove controls update the persisted cart line.
3. Variant products display one independent quantity row for each selected variant, preserving colour/options and the `productId::variantId` cart identity.
4. Product-detail add-to-cart also gives a green confirmation state; Buy Now continues directly to checkout.
5. Every one of the 24 mega-menu groups now displays a local WebP appliance photo plus a short EN/AR description after the group heading.
6. Reduced-motion preferences disable nonessential animation.

## Files changed

- `frontend/app/components/ProductCard.vue`
- `frontend/app/components/StoreHeader.vue`
- `frontend/app/pages/[locale]/products/[slug].vue`
- `frontend/app/composables/useCart.ts`
- `frontend/app/composables/cartCore.ts`
- `frontend/app/composables/storeNavigation.ts`
- `frontend/app/locales/en.json`
- `frontend/app/locales/ar.json`
- `frontend/app/assets/css/main.css`
- `frontend/public/images/menu/*.webp`

## Validation notes

Cart domain logic, core TypeScript files, extracted Vue script blocks, locale parity, local menu asset existence, and CSS parsing were checked in the build workspace. Backend unit tests: 37 passed, 2 skipped. `npm install` timed out in this environment, so Nuxt production build, Vitest and Playwright have not been executed here.
