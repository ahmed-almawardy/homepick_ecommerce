# Development, deployment and HTTPS certificates

This guide covers running Homepick locally, deploying staging and production, configuring the host's Nginx, issuing Let's Encrypt certificates, and renewing them.

## How the environments fit together

| | Development | Staging | Production |
|---|---|---|---|
| Compose file | `docker-compose.dev.yml` | `docker-compose.staging.yml` | `docker-compose.prod.yml` |
| Env file | `.env` (from `.env.development.example`) | `.env.staging` (from `.env.staging.example`) | `.env` (from `.env.production.example`) |
| Storefront | Nuxt dev server, hot reload | Compiled Nuxt build served by Bun | Compiled Nuxt build served by Bun |
| API | Uvicorn `--reload` | Uvicorn `--workers ${API_WORKERS:-2}` | Uvicorn `--workers 3` |
| Published ports | `localhost:3100` (storefront), `localhost:8100` (API), plus Postgres 5432 and Redis 6379 | `127.0.0.1:3400` / `127.0.0.1:8400` | `127.0.0.1:3300` / `127.0.0.1:8300` |
| Public access | none | host Nginx → HTTPS | host Nginx → HTTPS |

On servers, everything except Nginx runs in Docker:

```
Internet ──▶ host Nginx :80/:443 ──▶ 127.0.0.1:3300 frontend container ──▶ api:8000 (Docker network)
                 │                └─▶ 127.0.0.1:8300 api container      ──▶ db, redis (private network)
                 └─ reads certificates from /etc/letsencrypt-homepick (written by the certbot container)
```

- The API and storefront are published on `127.0.0.1` only. The internet reaches them through the host's Nginx.
- Postgres and Redis sit on an internal Docker network and are never published.
- The Nginx site is kept in the project as `nginx-config/ecommerce`. `scripts/nginx-update.sh` installs it as `/etc/nginx/sites-available/ecommerce`.
- Certbot runs in a one-off Docker container. Homepick's own host folders, `/etc/letsencrypt-homepick` (certificates) and `/var/www/homepick-acme` (challenge files), are bind-mounted into it, so certificates are written straight to the host. It never touches `/etc/letsencrypt`, which a certbot installed on the host may manage for other sites.

Staging and production can share one server: each has its own Compose project, volumes, ports, Nginx site and certificate. Give each its own hostname: by default `portal.homepickeg.com` for production and `staging.portal.homepickeg.com` for staging.

---

## 1. Development

Requirements: Docker Engine with Compose v2, Bash and Git.

```bash
./scripts/start-local.sh --seed   # first run: creates .env with a random SECRET_KEY, builds, starts, seeds demo data
./scripts/start-local.sh          # later runs: keeps your .env, database and stock
```

Open <http://localhost:3100/en> (Arabic: `/ar`) and the API docs at <http://localhost:8100/docs>.

| Task | Command |
|---|---|
| Start (same as the script without seeding) | `make local` (or `make local-seed`) |
| Start in the foreground with logs | `make dev` |
| Follow logs | `make logs` |
| Apply migrations | `make migrate` |
| Seed the demo catalog | `make seed` |
| Stop (keeps data) | `make down` |
| Backend / frontend tests | `make test-backend`, `make test-frontend`, `make test-e2e` |
| Make an account an admin | `docker compose -f docker-compose.dev.yml exec api python -m app.admin_cli promote you@example.com` |

The backend source is mounted into the API container and Uvicorn reloads on save. The storefront runs the Nuxt dev server with hot reload.

> The dev Compose file publishes ports **3100/8100**. Some README examples and the default `API_PUBLIC_URL=http://localhost:8000` in `.env.development.example` still use 3000/8000. Set `API_PUBLIC_URL=http://localhost:8100` (and register that callback with OAuth providers) if you test social login locally.

---

## 2. Prepare the server (once)

1. Install Docker Engine with the Compose v2 plugin, Nginx and curl. On Debian/Ubuntu:
   ```bash
   sudo apt-get update && sudo apt-get install -y nginx curl
   # Docker: follow https://docs.docker.com/engine/install/
   ```
   Certbot does **not** need to be installed on the host; it runs from the `certbot/certbot` image. If the host already has a certbot for other sites, **leave it as it is**: Homepick uses its own folders (see [Sharing the server with other sites](#sharing-the-server-with-other-sites)).
2. Open ports 80 and 443 (for example `sudo ufw allow 80,443/tcp`). Port 80 must stay open: Let's Encrypt validates and renews over it.
3. Create DNS `A` (and `AAAA`, if the server has IPv6) records for each hostname, pointing at the server.
4. Clone the repository, for example to `/home/ubuntu/homepick_ecommerce`. The commands below run from that directory.
5. Check the server: `sudo ./scripts/host-check.sh` (or `make host-check`). It changes nothing and reports other sites on this Nginx, whether Homepick's hostnames and ports are free, the host's own certbot setup, DNS and Docker. Fix anything marked ✗ before continuing.

### Sharing the server with other sites

Homepick is built to sit next to other sites on the same Nginx and Let's Encrypt setup without touching them:

| Shared thing | What Homepick does |
|---|---|
| Nginx | Adds only `sites-available/ecommerce` (+ link) and `snippets/ecommerce-*.conf`, with uniquely named upstreams (`ecommerce_*`) and TLS cache (`EcommerceSSL`). Every install is tested with `nginx -t` and rolled back on failure. |
| Hostnames | `nginx-update.sh` **refuses** to install if another site already uses a Homepick hostname (`NGINX_SERVER_NAME`). |
| Ports | Homepick publishes on `127.0.0.1:8300/3300` (production) and `8400/3400` (staging). The scripts **refuse** to continue if one of these is held by anything that isn't Homepick. Change `API_HOST_PORT` / `FRONTEND_HOST_PORT` in the env file if needed. |
| Let's Encrypt | Homepick's certbot container only sees `/etc/letsencrypt-homepick` (plus `/var/lib/letsencrypt-homepick` and `/var/www/homepick-acme`). `/etc/letsencrypt`, its account, renewal settings and hooks, and the host's certbot timer are left alone, and each certbot renews only its own certificates. |

---

## 3. Configure the host's Nginx (`nginx-config/`)

The site configuration is kept in the project so it is versioned with the code:

| Project file | Installed on the host as |
|---|---|
| `nginx-config/ecommerce` | `/etc/nginx/sites-available/ecommerce`, enabled by a link in `/etc/nginx/sites-enabled/` (or `/etc/nginx/conf.d/ecommerce.conf` on distributions without `sites-available`) |
| `nginx-config/snippets/ecommerce-acme.conf` | `/etc/nginx/snippets/` — serves Let's Encrypt challenges from `/var/www/homepick-acme` |
| `nginx-config/snippets/ecommerce-ssl.conf` | `/etc/nginx/snippets/` — TLS settings (Mozilla "intermediate"), optional HSTS |
| `nginx-config/snippets/ecommerce-proxy.conf` | `/etc/nginx/snippets/` — headers passed to the containers |

`nginx-config/ecommerce` is a template. Hostnames and ports are **not written in it**: its `{{PLACEHOLDERS}}` are filled in from the env files each time it is installed.

| Setting | Production (`.env`) | Staging (`.env.staging`) |
|---|---|---|
| `server_name` ← `NGINX_SERVER_NAME` | default `portal.homepickeg.com` | default `staging.portal.homepickeg.com` |
| API upstream ← `API_HOST_PORT` | default `8300` | default `8400` |
| Storefront upstream ← `FRONTEND_HOST_PORT` | default `3300` | default `3400` |

- If `NGINX_SERVER_NAME` is missing or empty, the default is used.
- To serve several hostnames, separate them with spaces: `NGINX_SERVER_NAME=portal.homepickeg.com www.portal.homepickeg.com`. All of them go into `server_name` and onto the certificate.
- Staging is served only when `.env.staging` exists on the server. Without it, the staging HTTPS server and hostnames are left out.
- The scripts refuse values that aren't plain hostnames or port numbers, a hostname used by both stacks, and two stacks on the same port.

The template contains:

- **upstreams** for each stack, pointing at the loopback ports above;
- **one port-80 server** with every hostname. It answers Let's Encrypt challenges and redirects everything else to HTTPS;
- **one HTTPS server per stack**, between `# @https prod` … `# @end` and `# @https staging` … `# @end` markers. Its `ssl_certificate` path names the certificate (`homepick`, `homepick-staging`).

So the usual setup is just the env files. Edit the template itself only to change the Nginx behaviour (timeouts, headers, extra locations).

**Install or update it on the host:**

```bash
sudo ./scripts/nginx-update.sh        # or: make nginx-update
./scripts/nginx-update.sh --print     # preview the rendered file, no root needed
```

The script:

1. fills in the placeholders from `.env` / `.env.staging`, and prints the hostnames and ports it used;
2. backs up the current site and snippets to `/var/backups/ecommerce-nginx/<date-time>/`;
3. stops if another site already uses a Homepick hostname, or a Homepick port is held by something else;
4. copies the files into `/etc/nginx`, enables the site, and creates `/var/www/homepick-acme`;
5. **leaves out an HTTPS block whose certificate doesn't exist yet**, so Nginx can start before you've issued certificates. It prints a line for each block it skips;
6. runs `nginx -t`. If the test fails, it restores the backup and stops, so a bad edit never takes the site down. If the only problem is IPv6 not being available on the host, it installs again without the `[::]` listeners;
7. reloads Nginx, or starts it if it isn't running.

Run it again whenever you change `NGINX_SERVER_NAME` or the `*_HOST_PORT` values, or anything in `nginx-config/`. Always edit the project copy; changes made directly in `/etc/nginx/sites-available/ecommerce` are overwritten by the next run. The certificate script runs `nginx-update.sh` itself, so after issuing a certificate there is nothing else to do.

> The HTTPS servers use `listen 443 ssl http2`, which works on all current Nginx versions. On Nginx 1.25.1 and later, `nginx -t` prints a deprecation *warning* for it, which is harmless.

---

## 4. Deploy production

1. **Configure.** Create the env file and keep it private:
   ```bash
   cp .env.production.example .env && chmod 600 .env
   ```
   `NGINX_SERVER_NAME` is already set to `portal.homepickeg.com`; change it if you serve another hostname.
   To offer the AI shopping assistant, also set `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN`, then switch it on in *Admin → Features* (see [AI_ASSISTANT.md](AI_ASSISTANT.md)).
   Also set at least `SECRET_KEY` (64+ random characters, e.g. `openssl rand -hex 48`), `POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `CORS_ORIGINS`, `FRONTEND_URL` and `API_PUBLIC_URL` (all `https://portal.homepickeg.com`, or your hostname), plus the Kashier, WhatsApp and OAuth credentials you use.
2. **Start the containers:**
   ```bash
   make prod          # docker compose -f docker-compose.prod.yml up -d --build --remove-orphans
   ```
   The API applies Alembic migrations on startup and runs Uvicorn with 3 workers.
3. **Check them locally:**
   ```bash
   curl http://127.0.0.1:8300/health
   docker compose -f docker-compose.prod.yml ps
   docker compose -f docker-compose.prod.yml exec api alembic current
   ```
4. **Nginx and HTTPS:** issue the certificate ([section 6](#6-issue-a-certificate)). This also installs the Nginx site ([section 3](#3-configure-the-hosts-nginx-nginx-config)) for `NGINX_SERVER_NAME`:
   ```bash
   sudo ./scripts/certbot-issue.sh -e ops@example.com
   ```
5. **First deploy only:**
   - Seed an empty catalog: `docker compose -f docker-compose.prod.yml exec api python -m app.seed`. Never seed a live store.
   - Register your account on the site, then promote it to admin: `docker compose -f docker-compose.prod.yml exec api python -m app.admin_cli promote you@example.com`.
6. **Set up renewal:** follow [section 7](#7-renew-certificates).

---

## 5. Deploy staging

Staging uses the same production Dockerfiles:

- **Storefront:** the image runs `bun run build`, and the container serves the compiled output with Bun (`bun .output/server/index.mjs`, the same as `bun run start`). No dev server and no hot reload.
- **API:** Uvicorn runs in workers mode, with `--workers ${API_WORKERS:-2}` and no `--reload`.

It has its own database, Redis, media and receipts volumes, so test orders and accounts never touch production.

1. **Configure:**
   ```bash
   cp .env.staging.example .env.staging && chmod 600 .env.staging
   ```
   Use **different** secrets and passwords from production. The hostname is `NGINX_SERVER_NAME` (default `staging.portal.homepickeg.com`); use the same one in the URLs, keep `KASHIER_ENV=test`, and adjust `API_WORKERS` (default 2). The default loopback ports are 8400 / 3400.
   `APP_ENV` stays `production`: the backend only accepts `development`, `test` or `production`, and this keeps production's safety checks (secure cookies, no debug).
2. **Start:**
   ```bash
   make staging       # docker compose --env-file .env.staging -f docker-compose.staging.yml up -d --build --remove-orphans
   curl http://127.0.0.1:8400/health
   ```
   Every Compose command for staging needs both `--env-file .env.staging` and `-f docker-compose.staging.yml`. `make staging-logs` and `make staging-down` do this for you.
3. **HTTPS** (`.env.staging` must exist, which enables staging in Nginx):
   ```bash
   sudo ./scripts/certbot-issue.sh --stack staging -e ops@example.com
   ```
4. **Seed and admin:** use the same commands as production, with `docker compose --env-file .env.staging -f docker-compose.staging.yml exec api …`.

Staging responses carry `X-Robots-Tag: noindex, nofollow`, so search engines don't index it.

---

## 6. Issue a certificate

Run this after the stack's containers are up and DNS for its hostnames points at the server:

```bash
sudo ./scripts/certbot-issue.sh -e ops@example.com                    # production
sudo ./scripts/certbot-issue.sh --stack staging -e ops@example.com    # staging

make cert-issue EMAIL=ops@example.com                  # same, via make
make cert-issue STACK=staging EMAIL=ops@example.com
```

| Option | Meaning |
|---|---|
| `--stack prod\|staging` | Which environment. Selects the `# @https <stack>` block, the Compose file and the env file. Default `prod`. |
| `-e EMAIL` | Contact address for your Let's Encrypt account. Optional but recommended. |
| `--staging` | Use Let's Encrypt's **test** CA (`make … STAGING=1`). Not related to `--stack staging`; see the tip below. |
| `--force` | Re-issue even if a valid certificate exists (`make … FORCE=1`). |
| `--skip-preflight` | Skip the reachability check in step 4. |

The **domains are not passed on the command line**. They come from `NGINX_SERVER_NAME` in the stack's env file (production default `portal.homepickeg.com`). The script reads them from the rendered HTTPS block, exactly as Nginx gets them, and takes the certificate name from its `ssl_certificate` path. That way Nginx and the certificate can't drift apart.

The script needs root because it changes the host's Nginx. It works in six steps:

1. **Checks:**
   - Nginx, curl, Docker Compose and the env file are present.
   - No Docker container still holds port 80 (such as an old Nginx container).
   - `NGINX_SERVER_NAME` and the ports in the env files are valid, and the two stacks don't overlap.
   - It warns, without stopping, if the API isn't answering yet.
2. **Port 80:** runs `scripts/nginx-update.sh`, so the host serves `/.well-known/acme-challenge/` for the domains. The HTTPS block is still left out at this point.
3. **Preflight:** drops a test file in `/var/www/homepick-acme` and fetches it through each domain. If one fails, it stops before contacting Let's Encrypt, so a DNS or firewall mistake doesn't use up the rate limit.
4. **Certificate:** runs `certbot certonly --webroot` in the certbot container (`docker compose … run --rm certbot`). The certificate is written to the host at `/etc/letsencrypt-homepick/live/homepick/` (or `homepick-staging/`).
5. **HTTPS:** runs `scripts/nginx-update.sh` again. Now that the certificate exists, the HTTPS block is included, tested and loaded.
6. **Check:** fetches `https://<first domain>/health`.

To add or remove hostnames later, change `NGINX_SERVER_NAME` in the env file and run the script again. Certbot expands or shrinks the certificate to match.

> **Tip:** Let's Encrypt limits how many certificates you can request. If you're unsure about DNS or the firewall, try `--staging` first. That gives an untrusted test certificate. Then run again with `--force` to replace it with a real one.

---

## 7. Renew certificates

Let's Encrypt certificates are valid for 90 days. `scripts/certbot-renew.sh` runs `certbot renew` in Docker. Certbot only renews certificates within 30 days of expiry, so the script is safe to run often. It renews Homepick's certificates in `/etc/letsencrypt-homepick` (production and staging) and reloads the host's Nginx only if one of them changed. Certificates in `/etc/letsencrypt` belong to the host's own certbot, which keeps renewing them on its own schedule.

Check that renewal works:

```bash
sudo ./scripts/certbot-renew.sh --dry-run     # or: make cert-renew-dry-run
```

Schedule it twice a day in **root's** crontab (`sudo crontab -e`):

```cron
17 3,15 * * * /home/ubuntu/homepick_ecommerce/scripts/certbot-renew.sh >> /var/log/homepick-certbot-renew.log 2>&1
```

| Command | Effect |
|---|---|
| `sudo ./scripts/certbot-renew.sh` / `make cert-renew` | Renew what's due, then test and reload Nginx if anything changed |
| `--dry-run` | Simulate against the test CA; changes nothing |
| `--force` | Renew now, even if not due |
| `--stack prod\|staging` | Which Compose and env file to run certbot with. By default it uses `.env` if present, otherwise `.env.staging`. All certificates are renewed either way. |

The script also pulls the latest certbot image, refuses to run twice at once, and logs with timestamps. Let's Encrypt no longer emails expiry reminders, so check the log now and then, or look at the expiry date directly:

```bash
sudo openssl x509 -enddate -noout -in /etc/letsencrypt-homepick/live/homepick/fullchain.pem
```

---

## 8. Update a deployment

```bash
cd /home/ubuntu/homepick_ecommerce
docker compose -f docker-compose.prod.yml exec -T db pg_dump -U nova nova_home > ~/nova_home-$(date +%F).sql   # back up first
git pull
make prod                          # rebuilds images; the API applies migrations on start
sudo ./scripts/nginx-update.sh     # only if nginx-config/ changed
curl -fsS https://portal.homepickeg.com/health
```

For staging, use `make staging`, and the staging Compose flags for the backup. Redeploying the containers doesn't touch Nginx or the certificates.

---

## 9. Troubleshooting

| Symptom | Check |
|---|---|
| `[site-env] ERROR: …` | A value in `.env` / `.env.staging` is invalid: `NGINX_SERVER_NAME` must be plain hostnames separated by spaces, ports must be numbers, and prod and staging can't share a hostname or port. |
| Wrong hostname in Nginx or on the certificate | Check `NGINX_SERVER_NAME` in the env file (unset means `portal.homepickeg.com`). Preview with `./scripts/nginx-update.sh --print`, then re-run `certbot-issue.sh`. |
| Preflight fails | `dig +short portal.homepickeg.com` shows this server's IP; port 80 is open in the firewall and the cloud security group. |
| `a Docker container is publishing port 80` | An old Nginx container is still running. Run `make prod` (it uses `--remove-orphans`) or find it with `docker ps`. |
| 502 after changing `API_HOST_PORT` / `FRONTEND_HOST_PORT` | The containers and Nginx both need the new port: run `make prod` (or `make staging`) and then `sudo ./scripts/nginx-update.sh`. |
| `nginx-update.sh`: Nginx rejected the configuration | The previous files were restored and the site is unaffected. Read the `nginx -t` error; it can also come from another site in `/etc/nginx/sites-enabled/` (for example two sites both claiming `default_server`). |
| 502 Bad Gateway | The containers aren't up or are unhealthy: `docker compose -f docker-compose.prod.yml ps`, `make prod-logs`, `curl http://127.0.0.1:8300/health`. |
| HTTPS shows the wrong site or certificate for staging | The staging certificate hasn't been issued yet, so its HTTPS block is left out. Run `certbot-issue.sh --stack staging`. |
| OAuth redirect mismatch or login loops | `API_PUBLIC_URL` / `FRONTEND_URL` must be the public `https://` origin, with the same callback registered at the provider. Recreate the API after changing env (`make prod`). |
| Restore an older Nginx config | Copy the files back from `/var/backups/ecommerce-nginx/<date-time>/` into `/etc/nginx/sites-available/` and `/etc/nginx/snippets/`, then `sudo nginx -t && sudo systemctl reload nginx`. |

Logs: `journalctl -u nginx`, `/var/log/nginx/error.log`, `make prod-logs`, `make staging-logs`, `/var/log/homepick-certbot-renew.log`.

---

## Reference

**Scripts** (`scripts/`)

| Script | Purpose |
|---|---|
| `start-local.sh [--seed]` | Local development stack |
| `host-check.sh` | Read-only check of the server: other sites, Homepick's hostnames and ports, both certbot setups, Docker, DNS, cron (root) |
| `nginx-update.sh [--print]` | Render `nginx-config/` from the env files, install it into the host's Nginx, test, reload (root) |
| `lib/site-env.sh` | Shared helper: reads `NGINX_SERVER_NAME` and the ports from `.env` / `.env.staging` |
| `certbot-issue.sh [--stack staging]` | Issue a certificate and enable its HTTPS server (root) |
| `certbot-renew.sh` | Renew certificates and reload the host's Nginx (root, cron) |

**Make targets**

| Target | Runs |
|---|---|
| `dev`, `local`, `local-seed`, `down`, `logs`, `migrate`, `seed` | Development |
| `test`, `test-backend`, `test-frontend`, `test-e2e` | Tests |
| `prod`, `prod-down`, `prod-logs` | Production containers |
| `staging`, `staging-down`, `staging-logs` | Staging containers |
| `host-check` | `host-check.sh` (uses sudo) |
| `nginx-update` | `nginx-update.sh` (uses sudo) |
| `cert-issue [STACK=staging] [EMAIL=…] [STAGING=1] [FORCE=1]` | `certbot-issue.sh` (uses sudo) |
| `cert-renew`, `cert-renew-dry-run` | `certbot-renew.sh` (uses sudo) |

**Files on the server**

| Path | Contents |
|---|---|
| `/etc/nginx/sites-available/ecommerce` (+ link in `sites-enabled/`) | The installed site, from `nginx-config/ecommerce` |
| `/etc/nginx/snippets/ecommerce-*.conf` | The installed snippets |
| `/var/backups/ecommerce-nginx/` | Backups made by each `nginx-update.sh` run |
| `/etc/letsencrypt-homepick/live/homepick/`, `homepick-staging/` | Homepick's current certificates and keys |
| `/etc/letsencrypt-homepick/renewal/*.conf` | Homepick's renewal settings |
| `/var/lib/letsencrypt-homepick/` | Certbot's working folder for Homepick |
| `/var/www/homepick-acme/` | Homepick's challenge files |
| `/etc/letsencrypt/` | **Not Homepick's.** Left to the host's own certbot and other sites |
