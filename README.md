# Homepick Atelier v6

![Homepick](frontend/public/brand/homepick-logo.svg)

Formerly NOVA HOME. Logo, colours and what the rename changed: [docs/BRAND.md](docs/BRAND.md).

AI shopping assistant (chat, voice notes, photos and voice calls, on Cloudflare Workers AI's free allowance), switched on in Admin → Features: [docs/AI_ASSISTANT.md](docs/AI_ASSISTANT.md).

A bilingual home appliance store built with Nuxt 4, Bun, Three.js and FastAPI. This release adds two product recommendation rows and a browsing history page. The original Flutter projects are included unchanged.

## Product recommendations

Below the product description, use the arrows, keyboard or a horizontal swipe to move through each row independently. Each row shows up to 14 active products and excludes the open product.

- **Related to items you've viewed** gives priority to categories from up to 12 recently opened products, then the current category. For a first visit, the open product guides suggestions. **See more** opens the browser's history at `/en/history` or `/ar/history`, with individual removal and a confirmation before clearing the list.
- **Customers who viewed this item also viewed** counts distinct browser keys that opened both products in the last 90 days. It takes at least two keys per pair to qualify. Repeated views from a single browser count once. When no pair qualifies, the store labels the row as similar picks. The offline demo and private preview use labeled examples.

The frontend posts recent IDs to `/api/v1/products/{slug}/recommendations` and resolves history through `/api/v1/products/history`. These requests use JSON bodies and private, non-cacheable responses. The endpoints read catalog and analytics records without saving a new history list or exposing visitor identifiers. Clearing local history does not delete existing store analytics events.

## Seen before

Open a product and go back to the catalog. Its photo now has a small “Seen before” label at the upper left. The same label appears on the home page, in saved items and when reopening the product. Hovering, scrolling or saving alone does not count as a view. All variants share one entry.

The browser stores the 200 most recently opened product IDs in local storage. Tabs, languages and accounts in the same browser profile share this history. Clearing site data removes it. No account is required. If storage is unavailable, history lasts for the current app session.

For v4 or v5 development stores, update both the backend and frontend in your existing project directory. Keep your .env, uploads and volumes, then run `./scripts/start-local.sh`. This update requires no new dependencies, migration or seed.

## Product photos and options

On desktop, hover over the main product photo to inspect details in a second panel. Click the photo for a full view. On a phone, tap the image, then tap again to zoom and swipe to pan. Use Escape or the close button to exit.

Hover over a photo tile or focus it with Tab to preview that variant. Move away to restore the selected photo. Click, tap or press Enter to select a variant and update the purchase details. The checked tile is the one used by the cart. The stock label reflects the catalog. A sold-out variant can be previewed.

## Reviews and sharing

Select the stars beneath a product name to read all comments. Filter by the selected variant to see just its reviews. Every visitor can read reviews. A signed-in buyer can submit one 1–5 star rating with a comment for each purchased variant, or one for an item sold without variants. Each review contributes once to the product score. The API verifies a paid order line for the exact item.

Use the share icon on any option to copy its link or open the device share sheet when available. The link opens that option in the current language. The share icon next to the overall rating links to the product without a variant. The static preview uses labeled sample reviews and disables submissions. See [review rules and endpoints](docs/REVIEWS.md).

## Upgrading from v3 or earlier

Back up your database and keep the existing development project directory, environment file, volumes and uploaded media. Update both the frontend and backend, then run `./scripts/start-local.sh` without seeding. The API startup runs `alembic upgrade head` to create the reviews table in migration `0004_verified_reviews`. When deploying separately, run the migration against the store database before starting the new API.

## Start here

From the extracted project directory, use Docker Compose v2 with support for `up --wait`, Bash and a free local port 3000.

```bash
./scripts/start-local.sh --seed
```

Open [English](http://localhost:3000/en) or [Arabic](http://localhost:3000/ar). Select **View in 3D** on the first campaign or a supported product page. For a quick tour, open [Forma](http://localhost:3000/en/products/nova-forma-espresso-machine), rotate the product and switch between Burnt orange, Sage green and Vanilla cream. The finish, stock and price follow the selected variant. Single-option products hide the variant selector.

Select **Compare** on a product card or product page, then add another from [Compare products](http://localhost:3000/en/compare). Try Forma, Pico and Linea Pro together. Each column has its own variant selector. Use **Differences only** to hide matching table rows. The browser remembers your comparison on this device across both languages.

The development dataset contains 33 appliances across seven categories, 59 active variants and four campaigns. To expand an existing development installation, keep its Compose project name and database volume, back up the database, update the source files, then run the command above. It inserts missing demo SKUs and keeps existing stock and prices. It also repairs legacy placeholder images and can add the original two variants on an untouched starter cooker. Avoid seeding a live commercial database.

Use `./scripts/start-local.sh` without the seed option for an existing catalog. Keep your original project folder and .env, database volumes and uploaded media when upgrading. The script preserves an existing .env and uses the original Compose project names. Only use a development .env with this script. Stop the stack with `make down`. Check logs with `make logs`.

For the private dashboard, register a customer locally, replace the example address with that account's email and run the following command. Then sign in at [Admin](http://localhost:3000/admin/login).

```bash
docker compose -f docker-compose.dev.yml exec api python -m app.admin_cli promote your-email@example.com
```

### Frontend only

Use Bun 1.4.5. For the test and type-check tools also install Node 22.12+ or 24. The production server runs on Bun.

```bash
cd frontend
bun install --frozen-lockfile
bun run demo
```

The demo enables sample data when FastAPI is unavailable. It uses port 3000. Use `bun run dev` for local development, or `bun run dev:lan` to listen on the network. When local Unix sockets are blocked, the development launcher builds and serves a snapshot and requires a restart after edits. With a standalone API, set `API_INTERNAL_URL` before building and `NUXT_API_INTERNAL_BASE` before running if the server is outside localhost port 8000. Use `bun run build` followed by `bun run start` for production. Leave `NUXT_PUBLIC_DEMO_CATALOG` unset in production.

See [implementation and validation](docs/STUDIO.md) for the model registry, Cython build, benchmarks and test scope.

## Storefront navigation, offers and translations

- The category navigation uses a hover/focus mega-menu with grouped, multi-column links. On touch-sized screens each category also has a dedicated expand button because mobile browsers do not have hover.
- The homepage places a four-slide `FeaturedOffersCarousel` directly after the category navigation. It advances left every five seconds, pauses while hovered/focused or when reduced motion is requested, and supports previous/next arrows plus four centered pagination dots.
- Offer artwork lives in `frontend/public/images/offers/`; the slide definitions and wraparound behavior are in `frontend/app/composables/offerCarouselCore.ts`. Replace these neutral Homepick assets with campaign images that you own or are licensed to use.
- Localized routes are `/en` and `/ar`. Translation files are discovered from `frontend/app/locales/*.json`; each catalog declares `languageName` and `direction` (`ltr` or `rtl`). Add further locales by following [`docs/LOCALIZATION.md`](docs/LOCALIZATION.md). Missing keys fall back to English, and the frontend unit tests check that the English and Arabic catalogs remain in sync.

## Included

- **Frontend:** Nuxt 4, Vue 3, TypeScript, responsive storefront, hover mega-menu, four-slide offer carousel, `/en` + `/ar` and extensible JSON translations, product/category listing, product detail, cart, account screens, registration/login, checkout and payment-return state.
- **Backend:** FastAPI, Pydantic v2, pydantic-settings, async SQLAlchemy 2, PostgreSQL, Alembic, Redis.
- **Identity:** email/password registration with normalized phone numbers, Google/Facebook/Apple OAuth entry points, one customer record with multiple linked provider identities, access/refresh JWT cookies, Redis-backed token revocation, explicit provider-link flow for authenticated customers.
- **Commerce:** database-backed products, Redis-cached catalog/category/product reads, server-priced orders, delivery details, Kashier hosted checkout session, signed webhook validation, order-status transition, stock adjustment after payment confirmation, PDF receipts.
- **Messaging:** WhatsApp Cloud API integration hooks for opt-in welcome templates and an approved receipt template with a PDF document header.
- **Operations:** separate development and production Compose files, Dockerfiles, health endpoint, GitHub Actions CI and SSH deployment workflows.

## Quick start — development

Requirements: Docker Engine + Docker Compose v2, Git.

```bash
cp .env.development.example .env
# Edit .env and set a long random SECRET_KEY before sharing this environment.
make dev
```

In another terminal, seed the starter catalog:

```bash
docker compose -f docker-compose.dev.yml exec api python -m app.seed
```

Open:

- Storefront: http://localhost:3000
- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health

The development compose stack runs PostgreSQL, Redis, FastAPI and Nuxt. The API container applies Alembic migrations before starting. `make down` stops the stack but keeps named development volumes.

## Environment configuration

Start from `.env.example` or `.env.development.example`. Keep real secrets only in local `.env` or your deployment secret manager. Never commit `.env`.

### Core

- `SECRET_KEY`: unique random value; at least 48 characters in production.
- `DATABASE_URL`: async PostgreSQL URL (`postgresql+asyncpg://...`).
- `REDIS_URL`: Redis connection string.
- `CORS_ORIGINS`: comma-separated exact browser origins.
- `COOKIE_SECURE=true` and HTTPS are required in production. The production Compose topology serves `/api/*` and `/health` through the same domain as the Nuxt storefront.

### OAuth callback URLs

The API exposes `GET /api/v1/auth/providers` to show which providers are configured and the exact callback URL the backend will send. The frontend disables unconfigured buttons and explains why. The callback URL is built from `API_PUBLIC_URL`, not from a reverse-proxy `Host` header.

For local development with the Compose ports exposed, use:

- Google: `http://localhost:8000/api/v1/auth/google/callback`
- Facebook: `http://localhost:8000/api/v1/auth/facebook/callback`

For production, use the public HTTPS origin (the same host that proxies `/api/*` to FastAPI), for example `https://store.example.com/api/v1/auth/google/callback`. Set `API_PUBLIC_URL=https://store.example.com` and register the exact same URL in each provider console. Scheme, hostname, path and trailing slash must match exactly.

**Google:** create a Web application OAuth client, add the callback under Authorized redirect URIs, configure the OAuth consent screen, and set `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`. Request only `openid email profile`. Google requires the callback URI to exactly match an authorized redirect URI.

**Facebook:** add the Facebook Login product to a Meta app, enable Web OAuth, add the callback to Valid OAuth Redirect URIs, request the `email` and `public_profile` permissions, and set `FACEBOOK_CLIENT_ID` and `FACEBOOK_CLIENT_SECRET`. The current Graph API version defaults to `v26.0` and can be changed using `FACEBOOK_GRAPH_VERSION`. Facebook does not return the OIDC `email_verified` claim in the `/me` profile, so a matching email is not silently merged with an existing password account; the customer must sign in first and explicitly link Facebook.

**Apple:** create a Services ID, associate the website domain with an enabled primary App ID, add the exact return URL, generate a valid Apple client-secret JWT, and set `APPLE_CLIENT_ID` and `APPLE_CLIENT_SECRET`. The generated secret expires and must be rotated. Apple uses `response_mode=form_post`; the site must use HTTPS and `COOKIE_SECURE=true` so the signed OAuth-state cookie is sent on Apple's cross-site POST. The API reports Apple as unavailable when this requirement is not met.

**Account matching rule:** Google/Apple accounts with a provider-verified email may be attached to the existing customer with that same email. The backend refuses to merge an unverified email claim. A logged-in customer can explicitly link another configured identity through `/api/v1/auth/{provider}/link`. Provider identities are unique by `(provider, subject)`; a provider account cannot be linked to two customers.

**Instagram limitation:** there is no supported general-purpose Instagram personal-account OAuth sign-up for an ordinary shopping customer. Meta's current Instagram APIs are for professional Business/Creator accounts, not personal shopper accounts. Instagram Basic Display (the older consumer-profile API) was discontinued. For this reason, Homepick does not show a misleading “Sign up with Instagram” button. A separate “Connect Instagram Business” feature can be implemented for the store owner's professional account, but it must not be used as consumer customer authentication.

### OAuth troubleshooting

1. Copy the environment template to the project-root `.env`, then enter real provider credentials. The example files intentionally contain empty values; blank credentials cannot perform a real OAuth login.
2. Start the API and inspect `curl http://localhost:8000/api/v1/auth/providers`. Each provider reports `configured`, `available`, a safe explanation, and the exact callback URI. This endpoint never returns a client secret.
3. Copy each callback URI from that endpoint into the matching provider dashboard exactly. In production, set `API_PUBLIC_URL` to the public HTTPS origin and register the HTTPS callback through the same host. Do not set it to the internal Docker hostname `api`.
4. After changing `.env`, recreate the API container so Docker supplies the updated environment and Python re-registers the OAuth clients: `docker compose -f docker-compose.dev.yml up -d --build --force-recreate api`. A normal browser refresh or `docker compose restart api` does not replace environment variables captured when the container was created.
5. Google: check OAuth consent-screen publishing/test-user status and Authorized redirect URIs. Facebook: check Facebook Login > Settings > Valid OAuth Redirect URIs, app mode/roles, and the `email` permission. Apple: use a Services ID, verified HTTPS domain/return URL, valid signing key/client-secret JWT, HTTPS and `COOKIE_SECURE=true`.
6. If the provider is marked available but the callback still fails, inspect `docker compose -f docker-compose.dev.yml logs --tail=200 api`. The backend now logs the underlying callback exception while returning a generic message to the browser. Never paste client secrets, Apple private keys, or access tokens into support messages.

### Kashier

Create a Kashier developer/sandbox account and set `KASHIER_ENV=test`, `KASHIER_API_KEY`, `KASHIER_SECRET_KEY`, and `KASHIER_MERCHANT_ID`. The API creates a one-time hosted payment session and sends a `serverWebhook` URL. Configure/allow the public webhook URL:

`https://store.example.com/api/v1/webhooks/kashier`

The webhook validates the `x-kashier-signature` header using the Payment API Key and reads `data.status`. **A redirect to the storefront does not mark an order paid.** Switch `KASHIER_ENV=live` only after Kashier enables the live merchant profile and you have completed their go-live checklist. Test mode does not move real money.

### WhatsApp Cloud API

Set `WHATSAPP_ENABLED=true`, `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, and the Graph API version. Create and approve templates matching the configured names:

- `WHATSAPP_WELCOME_TEMPLATE` — one body text variable for the customer's name.
- `WHATSAPP_RECEIPT_TEMPLATE` — document header and two body text variables (order number and total).

Customers must explicitly opt in using the registration checkbox. The implementation uses template messages because proactive business-initiated notifications require approved templates and valid opt-in under WhatsApp's platform rules. The PDF is uploaded to WhatsApp media first, then referenced by media ID in the template. Receipt delivery is idempotency-guarded, and it is not marked as sent while WhatsApp is disabled. Configure the template structure and language in Meta to match the variables used by the code.

## Production deployment

Production and staging run PostgreSQL, Redis, the API and the storefront in Docker. Nginx runs on the host, configured from `nginx-config/ecommerce` with the hostname from `NGINX_SERVER_NAME` in `.env` (default `portal.homepickeg.com`), and Let's Encrypt certificates are issued by a certbot container into the host's `/etc/letsencrypt`. The full guide is **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)**: development, server setup, production and staging deploys, Nginx, issuing certificates and renewing them.

In short, on the server:

```bash
cp .env.production.example .env          # fill in secrets; NGINX_SERVER_NAME defaults to portal.homepickeg.com
make prod                                 # containers
sudo ./scripts/certbot-issue.sh -e ops@example.com   # Nginx site + certificate + HTTPS
sudo ./scripts/certbot-renew.sh --dry-run            # then add certbot-renew.sh to root's crontab
```

Production containers use restart policies, a private database/Redis network, persistent volumes and a non-root API process. Before a real launch, configure backups, log aggregation, monitoring, TLS, firewall policy, admin/catalog operations, transactional email, rate limiting, CSRF/origin controls, email/phone verification and a tested restore procedure. Review cookie domain/path and same-site policy if frontend/API use different registrable domains.

## GitHub Actions

- `ci.yml` provisions PostgreSQL 17, runs Alembic and backend unit/API/database integration tests, then runs frontend unit tests, type checking, a Nuxt production build, and Playwright browser UI/end-to-end tests on PRs and pushes to `main`/`develop`.
- `deploy-dev.yml` deploys `develop` to a dev host over SSH.
- `deploy-prod.yml` deploys `main` to a GitHub `production` environment (enable required reviewers on that environment if approval is desired).

Add these repository/environment secrets:

- Dev: `DEV_HOST`, `DEV_USER`, `DEV_SSH_KEY`, `DEV_PORT` (optional), `DEV_DEPLOY_PATH`.
- Production: `PROD_HOST`, `PROD_USER`, `PROD_SSH_KEY`, `PROD_PORT` (optional), `PROD_DEPLOY_PATH`.

The remote deployment directory must already contain the repository clone and its own protected `.env`. GitHub Actions never transfers local secrets to the host.

## API outline

- `POST /api/v1/auth/register`, `/login`, `/refresh`, `/logout`; `GET /api/v1/auth/me`
- `GET /api/v1/auth/{google|facebook|apple}/login`
- `GET /api/v1/auth/{google|facebook|apple}/link` (requires an authenticated session)
- `GET /api/v1/products`, `/categories`, `/{slug}`
- `POST /api/v1/orders` (authenticated; server calculates prices and delivery)
- `GET /api/v1/orders`, `GET /api/v1/orders/{order_number}` (owner only), `GET /api/v1/orders/{order_number}/receipt.pdf` (owner-only receipt download)
- `POST /api/v1/webhooks/kashier` (provider signature required)

## Testing locally

```bash
cd backend
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt -r requirements-build.txt ruff
python setup.py build_ext --inplace
python -m pytest -q
ruff check app tests
python -m compileall -q app alembic tests
```

Frontend checks:

```bash
cd frontend
bun install --frozen-lockfile
bun run test:unit
bun run typecheck
bun run build
bunx playwright install chromium
bun run test:e2e
```

## Important implementation notes

- The sample catalog uses original, generic appliance product renders stored under `frontend/public/images/products/`. They are not manufacturer-authorized brand photos. Replace them with licensed manufacturer/distributor media before commercial launch.
- The seed catalog is fictional demo content and demo prices, not current Fresh prices or real inventory.
- The current checkout flow creates an order, asks Kashier for a hosted session and trusts only verified provider webhook data for the paid state. Catalog cache entries expire automatically (60–300 seconds); product create/update/archive operations also invalidate matching catalog cache entries. The TTL remains a fallback if Redis is unavailable. Successful payment webhooks are checked against order amount/currency; duplicate cart lines are aggregated and per-product quantity is capped. The account area includes order history, payment retry for eligible orders, and authenticated receipt download. For production-grade stock reservation, add expiring inventory reservations and a reconciliation worker to handle abandoned sessions and late webhook delivery.
- Before opening to real shoppers, finish payment-session retry/reconciliation, customer email verification, password reset, tax/invoice rules, delivery zones, inventory reservations and a production media backup/retention policy.
- Social OAuth requires registered app credentials, approved scopes, valid redirect URLs, domain verification and (where applicable) provider app review. Apple requires a valid time-limited client-secret JWT.


## Automated test strategy

The repository separates the test layers so a green unit-test run is not mistaken for a verified deployment:

- **Backend unit tests:** `cd backend && python -m pytest tests/unit -q`
- **Backend API integration tests:** `cd backend && python -m pytest tests/integration -q`
- **Frontend unit tests:** `cd frontend && bun install --frozen-lockfile && bun run test:unit`
- **Browser UI and end-to-end tests:** `cd frontend && bunx playwright install chromium && bun run test:e2e`
- **Frontend production checks:** `cd frontend && bun run typecheck && bun run build`

The real-PostgreSQL integration tests use `TEST_DATABASE_URL`. **It must point to a dedicated database whose name ends in `_test`**: the fixture deliberately truncates test tables and refuses database names that do not end in `_test`. Never point it at development or production data. GitHub Actions provisions PostgreSQL 17 with a dedicated `nova_home_test` database, runs `alembic upgrade head`, and then tests registration and checkout persistence. Without `TEST_DATABASE_URL`, those tests are skipped intentionally rather than pretending a fake session is a database integration test. Kashier network calls are mocked during tests; no live payment is initiated. Playwright tests run against the built Bun server with the sample catalog fallback, so they do not require provider credentials.

### Rebuilding after backend dependency changes

Docker caches the Python dependency layer. After editing `backend/requirements.txt`, rebuild the API image before restarting it:

```bash
docker compose -f docker-compose.dev.yml build --no-cache api
docker compose -f docker-compose.dev.yml up -d
docker compose -f docker-compose.dev.yml logs -f api
```

The `itsdangerous` dependency is required by Starlette `SessionMiddleware`, which Authlib uses for signed OAuth state/session handling. Do not remove that middleware to work around a missing dependency.

For local real-PostgreSQL integration tests, create a separate database first (never use `nova_home`):

```bash
docker compose -f docker-compose.dev.yml exec db createdb -U nova nova_home_test
docker compose -f docker-compose.dev.yml exec \
  -e TEST_DATABASE_URL=postgresql+asyncpg://nova:nova_dev_password@db:5432/nova_home_test \
  api pytest tests/integration -q
```

Replace the example password with the value configured in your `.env`.

## Administrator dashboard

The administration workspace is available at `http://localhost:3000/admin` and is separate from the public storefront. Access is restricted to users whose database `role` is `admin` or `super_admin`; ordinary customers cannot read admin APIs.

### First-time administrator setup

1. Register a normal customer account through the storefront.
2. Apply the current Alembic migrations (the development API command runs `alembic upgrade head` at startup).
3. Promote that existing account from inside the API container:

   ```bash
   docker compose -f docker-compose.dev.yml exec api \
     python -m app.admin_cli promote your-admin-email@example.com
   ```

4. Open `http://localhost:3000/admin/login` and sign in with that account.
5. Seed the initial catalog and four offer banners if the local store has not been seeded yet:

   ```bash
   docker compose -f docker-compose.dev.yml exec api python -m app.seed
   ```

The CLI is intentionally not exposed as an HTTP endpoint. Never grant administrator privileges through customer registration fields.

### Dashboard data and analytics

The dashboard supports Week, Month, Year and custom date ranges. It reports paid revenue, order totals and payment states, customer registrations, active/low-stock products, best-selling products, most viewed products, most added-to-cart products and recent orders. Every dashboard chart (sales, customer registrations, payment status, best-selling products, most-viewed products and most-added-to-cart products) is interactive and can be downloaded as CSV or PNG. The full overview can also be exported as a CSV report.

`POST /api/v1/analytics/events` records `view` and `add_to_cart` events for real catalog product UUIDs. Product view and cart analytics therefore begin accumulating after this tracking update is deployed; old browsing behavior cannot be reconstructed retroactively. Paid sales and payment status come from persisted orders and verified Kashier callbacks, not generated demo chart values.

The dashboard includes product create/update/archive, offer create/update/activate/deactivate/delete, customer lookup, order listing and payment ledger views. Offer campaigns support separate English and Arabic headings and subtitles, start/end schedules, display order and a local image URL. The public carousel consumes the four highest-priority active offers.

Product and offer images can use local storefront paths such as `/images/products/refrigerator.webp` and `/images/offers/offer-1.webp`, approved HTTPS media URLs, or images uploaded directly from the admin forms. Admin uploads accept JPEG, PNG and WebP files up to 10 MB, validate file signatures, and save them under `MEDIA_DIR` (default `/app/media`). Development persists files in `backend/media`; production persists them in the `media_prod` Docker volume. Back up this volume alongside PostgreSQL. The bundled sample images are original generic Homepick appliance photography, not manufacturer-authorized brand photography; replace them with licensed manufacturer/distributor product images before commercial launch.

## Flutter mobile applications

The `mobile/` workspace contains separate Homepick customer and administrator Flutter apps. Each targets Android and iOS. See [`mobile/README.md`](mobile/README.md) for native runner generation, API configuration, testing, CI, and release-build instructions.

## Product galleries and selectable variants

Product details support shared product photo galleries plus option-specific variant photos/videos, SKU, colour, price, stock, description and specifications. Variant selection updates the product gallery and purchase panel, and checkout posts the selected `variant_id` so the API validates price and inventory server-side. Administrator management is available in **Admin → Products**. See [`docs/PRODUCT_VARIANTS_AND_MEDIA.md`](docs/PRODUCT_VARIANTS_AND_MEDIA.md) for the media JSON format, API endpoints, upload limits, migration and tests.

## Recent storefront interaction update

Product cards now animate successful cart additions and switch to inline quantity controls with increase, decrease and remove actions. Products with options show independent cart controls for every selected variant. The header cart icon/count also animates when cart quantities change. Mega-menu groups include locally bundled WebP category photography and localized descriptions in English and Arabic.

See [`docs/CART_QUANTITY_AND_MEGA_MENU.md`](docs/CART_QUANTITY_AND_MEGA_MENU.md) for behavior, asset replacement and test details.
