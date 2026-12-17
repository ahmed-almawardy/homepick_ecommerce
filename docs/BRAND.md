# Homepick brand

The store is called **Homepick** (Arabic: **هوم بيك**). It was previously NOVA HOME.

## Logo

![Homepick logo](../frontend/public/brand/homepick-logo.svg)

**The symbol is a custom capital H** that is also a saltbox house:

- the left upright is tall, with a rounded top;
- the right upright is shorter, and its top is cut at the roof pitch;
- the crossbar slopes down at the same pitch.

The orange dot in the upper counter is **the pick**: the thing you chose. The same dot is the dot of the *i* in the wordmark, tying the symbol to the name.

**The wordmark** is lowercase `homepick` in Manrope, "home" in bold and "pick" in medium, outlined so it looks the same everywhere.

| Colour | Hex | Use |
|---|---|---|
| Forest | `#1c3326` | Symbol and wordmark on light backgrounds; favicon tile |
| Paper | `#fcfbf6` | Background; symbol and wordmark on dark backgrounds |
| Burnt orange | `#bf4b1c` | The pick on light backgrounds |
| Lime | `#dcf88a` | The pick on dark backgrounds |

Keep the pick orange (or lime on dark), and don't recolour the symbol in other colours. Leave clear space around the logo of at least the height of the pick dot.

### Files

| File | Use |
|---|---|
| `frontend/public/brand/homepick-logo.svg` | Full logo for light backgrounds |
| `frontend/public/brand/homepick-logo-reverse.svg` | Full logo for dark backgrounds |
| `frontend/public/brand/homepick-mark.svg` | Symbol only |
| `frontend/public/brand/homepick-app-icon.svg`, `icon-192.png`, `icon-512.png` | App icons (full-bleed square; platforms apply their own mask) |
| `frontend/public/favicon.svg`, `favicon.ico`, `apple-touch-icon.png` | Browser icons |
| `frontend/app/components/HomepickLoader.vue`, `PageLoadingOverlay.vue` | The loading spinner and the full-screen page loader (see Loading below) |
| `frontend/app/components/HomepickMark.vue` | The logo in the storefront and admin. Sized by the parent's font-size and coloured by `color` and `--brand-pick`. |
| `mobile/packages/nova_core/.../nova_widgets.dart` → `HomepickSymbolPainter` | The symbol in the Flutter apps |

### Regenerating

The logo is built from code in `scripts/brand/`, using the 48-unit grid geometry in `h_mark.py`:

```bash
pip install fonttools brotli shapely cairosvg pillow
mkdir -p /tmp/manrope && (cd /tmp/manrope && npm pack @fontsource/manrope && tar -xzf fontsource-manrope-*.tgz)   # Manrope .woff files, outside the repo
python3 scripts/brand/build_logo.py /tmp/manrope/package/files /tmp/homepick-logo
python3 scripts/brand/preview.py /tmp/homepick-logo                   # PNG icons + preview board
```

Copy the results into `frontend/public/` and `frontend/public/brand/`. Rebuild `HomepickMark.vue` from `component.json`, and the Flutter outline from `h_mark.points(h_mark.shape())`.

## Loading

![Homepick loader](homepick-loader.gif)

While data loads, the store shows the **Homepick loader**: the H inside a ring, with an arc and the orange pick circling it in a loop.

| Where | What shows |
|---|---|
| Changing page, while the next page's data loads | Full-screen loader with the wordmark (`PageLoadingOverlay.vue`, in `app.vue`). It appears only if loading takes longer than 200 ms, so fast page changes never flash it. Once shown, it stays at least 400 ms. |
| Data loaded inside a page (browsing history, reviews, compare, admin lists and dashboard, admin session check) | `<HomepickLoader />` in place of the content, with a label such as "Loading orders…" |
| Inside a line of text (compare search, compare columns, review check) | `<HomepickLoader size="inline" />` |

It announces "Loading…" (Arabic: "جارٍ التحميل…") to screen readers through `role="status"`. With *reduce motion* turned on, the pick pulses in place instead of circling.

To show it for work of your own, use `<HomepickLoader v-if="loading" label="Loading …" />`, or call `useLoadingIndicator().start()` and `.finish()` to show the full-screen version.

## What the rename changed, and what it kept

Everything people see now says Homepick:

- storefront text in English and Arabic, page titles and the favicon;
- account and API messages, the PDF receipt and its file name;
- the admin dashboard and the mobile app names;
- the catalog's `brand` field, and the docs.

Migration `0005_homepick_brand` renames the stored brand (`NOVA HOME` → `Homepick`) and the offer badge (`NOVA PICKS` → `HOMEPICK SELECT`). It only changes rows that still have those original values, and it can be reversed.

These names were deliberately **kept**, because changing them would break existing data, links or installs:

| Kept | Why |
|---|---|
| Product slugs and SKUs (`nova-forma-espresso-machine`, …) | Existing links, orders and seeded rows refer to them |
| Compose project names `nova-home-dev`, `nova-home-prod` | Docker volume names (database, uploads, receipts) are derived from them |
| Database name and user (`nova_home`, `nova`) | Existing databases and connection strings |
| Browser storage keys and cookies | Renaming would empty carts, saved items and history, and sign everyone out |
| Mobile bundle IDs (`com.novahome.customer`, `com.novahome.admin`) | App stores would treat the apps as new apps |
| Internal code names (`novaColors`, `nova_core`, `.nova-*` CSS classes) | Not visible to anyone; renaming is churn |

New things created during the rebrand use the new name: the staging Compose project (`homepick-staging`), the certificates (`homepick`, `homepick-staging`) and the renewal log.
