.PHONY: dev local local-seed down logs migrate seed test test-backend test-frontend test-e2e lint prod prod-down prod-logs staging staging-down staging-logs host-check nginx-update cert-issue cert-renew cert-renew-dry-run

# Root-only targets use sudo unless make itself runs as root.
SUDO ?= $(if $(filter 0,$(shell id -u)),,sudo)

dev:
	cp -n .env.development.example .env || true
	docker compose -f docker-compose.dev.yml up --build

# Local development via scripts/start-local.sh (keeps an existing .env and data).
local:
	./scripts/start-local.sh

local-seed:
	./scripts/start-local.sh --seed

down:
	docker compose -f docker-compose.dev.yml down

logs:
	docker compose -f docker-compose.dev.yml logs -f --tail=100

migrate:
	docker compose -f docker-compose.dev.yml exec api alembic upgrade head

seed:
	docker compose -f docker-compose.dev.yml exec api python -m app.seed

test: test-backend test-frontend

test-backend:
	cd backend && python -m pytest -q

test-frontend:
	cd frontend && bun run test:unit

test-e2e:
	cd frontend && bun run test:e2e

# Production: db, redis, api and frontend in Docker; Nginx runs on the host.
# --remove-orphans also drops containers from older layouts (e.g. a dockerized nginx).
prod:
	docker compose -f docker-compose.prod.yml up -d --build --remove-orphans

prod-down:
	docker compose -f docker-compose.prod.yml down

prod-logs:
	docker compose -f docker-compose.prod.yml logs -f --tail=100

# Staging: production-style builds (compiled Nuxt via Bun, Uvicorn workers) using .env.staging.
STAGING_COMPOSE = docker compose --env-file .env.staging -f docker-compose.staging.yml

staging:
	$(STAGING_COMPOSE) up -d --build --remove-orphans

staging-down:
	$(STAGING_COMPOSE) down

staging-logs:
	$(STAGING_COMPOSE) logs -f --tail=100

# Read-only check of the server: other Nginx sites, Homepick's ports, the host's own certbot, DNS.
host-check:
	$(SUDO) ./scripts/host-check.sh

# Host Nginx: install nginx-config/ecommerce (+ snippets) into /etc/nginx and reload.
nginx-update:
	$(SUDO) ./scripts/nginx-update.sh

# Certificates: certbot runs in Docker and writes to the host's /etc/letsencrypt-homepick
# (Homepick's own folder; /etc/letsencrypt and the host's certbot are left alone).
# Domains come from the "# @https <stack>" block in nginx-config/ecommerce.
# make cert-issue [STACK=staging] [EMAIL=ops@example.com] [STAGING=1] [FORCE=1]
# STACK picks the environment (prod|staging); STAGING=1 uses Let's Encrypt's test CA.
STACK ?= prod

cert-issue:
	$(SUDO) ./scripts/certbot-issue.sh --stack $(STACK) $(if $(EMAIL),-e $(EMAIL)) $(if $(STAGING),--staging) $(if $(FORCE),--force)

cert-renew:
	$(SUDO) ./scripts/certbot-renew.sh

cert-renew-dry-run:
	$(SUDO) ./scripts/certbot-renew.sh --dry-run
