#!/usr/bin/env bash
# Obtain a Let's Encrypt certificate for one stack (prod or staging) and enable
# its HTTPS server in the host's Nginx.
#
#   sudo scripts/certbot-issue.sh [--stack prod|staging] [-e ops@example.com] [--staging] [--force]
#
# Domains come from NGINX_SERVER_NAME in the stack's env file (.env, default
# portal.homepickeg.com; .env.staging, default staging.portal.homepickeg.com), via
# the "# @https <stack>" block of nginx-config/ecommerce, which also names the certificate.
# Certbot runs in Docker (the "certbot" service of the stack's Compose file) and writes to
# Homepick's own folders on the host: certificates in /etc/letsencrypt-homepick, challenge
# files in /var/www/homepick-acme (served by the host's Nginx). It never reads or changes
# /etc/letsencrypt or other sites' certificates, which the host's own certbot may manage.
# Nginx keeps serving traffic throughout.
set -euo pipefail
cd "$(dirname "$0")/.."

SITE_SRC=nginx-config/ecommerce
# shellcheck source=scripts/lib/site-env.sh
source scripts/lib/site-env.sh
LE_DIR="$HOMEPICK_LE_DIR"
WEBROOT="$HOMEPICK_ACME_DIR"

usage() {
  cat <<'EOF'
Usage: sudo scripts/certbot-issue.sh [--stack prod|staging] [options]

      --stack STACK     prod (default) or staging. Picks the "# @https STACK" block in
                        nginx-config/ecommerce, the Compose file and the env file
                        (.env / .env.staging)
  -e, --email EMAIL     Contact email for the Let's Encrypt account (recommended)
      --staging         Use the Let's Encrypt *test* CA (unrelated to --stack staging)
      --force           Re-issue even if a valid certificate exists
                        (use this after a --staging test to get a real certificate)
      --skip-preflight  Skip the HTTP reachability check before contacting Let's Encrypt
  -h, --help            Show this help

Domains: NGINX_SERVER_NAME in .env (prod, default portal.homepickeg.com) or
.env.staging (staging, default staging.portal.homepickeg.com); several hostnames may be
separated by spaces. Change it, then run this script again.
EOF
}

log()  { printf '[certbot-issue] %s\n' "$*"; }
fail() { printf '[certbot-issue] ERROR: %s\n' "$*" >&2; exit 1; }

stack=prod
email=""
test_ca=false
force=false
preflight=true
while [[ $# -gt 0 ]]; do
  case "$1" in
    --stack)     [[ $# -ge 2 ]] || fail "$1 needs a value"; stack="$2"; shift 2 ;;
    -e|--email)  [[ $# -ge 2 ]] || fail "$1 needs a value"; email="$2"; shift 2 ;;
    --staging)   test_ca=true; shift ;;
    --force)     force=true; shift ;;
    --skip-preflight) preflight=false; shift ;;
    -h|--help)   usage; exit 0 ;;
    *) usage >&2; fail "unknown option: $1" ;;
  esac
done

case "$stack" in
  prod)    env_file=.env;         env_example=.env.production.example ;;
  staging) env_file=.env.staging; env_example=.env.staging.example ;;
  *) fail "--stack must be prod or staging" ;;
esac
compose=(docker compose --env-file "$env_file" -f "docker-compose.$stack.yml")

# ---------------------------------------------------------------- prerequisites
[[ $EUID -eq 0 ]] || fail "run as root (sudo): this script changes the host's Nginx."
command -v nginx >/dev/null 2>&1 || fail "Nginx is not installed on this host (e.g. apt-get install nginx)."
command -v curl  >/dev/null 2>&1 || fail "curl is required."
docker compose version >/dev/null 2>&1 || fail "Docker Compose v2 is required (certbot runs in a container)."
[[ -f "$env_file" ]] || fail "$env_file not found. Create it from $env_example first."
[[ -f "$SITE_SRC" ]] || fail "$SITE_SRC not found."

# A Docker container publishing port 80 (e.g. an old nginx service) would block host Nginx.
if [[ -n "$(docker ps -q --filter publish=80 2>/dev/null || true)" ]]; then
  fail "a Docker container is publishing port 80. Remove it first (make prod / make staging use --remove-orphans)."
fi

# ---------------------------------------------------------------- domains (from the env files)
load_site_env
if [[ "$stack" == prod ]]; then api_port="$PROD_API_PORT"; else api_port="$STAGING_API_PORT"; fi

# Read the stack's HTTPS block from the rendered site, exactly as Nginx will get it.
block="$(./scripts/nginx-update.sh --render | awk -v s="$stack" '
  $0 ~ "^[[:space:]]*#[[:space:]]*@https[[:space:]]+" s "([[:space:]]|$)" { f = 1; next }
  f && /^[[:space:]]*#[[:space:]]*@end/ { exit }
  f')"
[[ -n "$block" ]] || fail "no '# @https $stack' block in $SITE_SRC."
read -r -a domains <<<"$(sed -n 's/^[[:space:]]*server_name[[:space:]]\{1,\}\([^;]*\);.*/\1/p' <<<"$block" | head -n1)"
[[ ${#domains[@]} -gt 0 ]] || fail "no server_name in the '@https $stack' block of $SITE_SRC."
cert_name="$(sed -n 's#^[[:space:]]*ssl_certificate[[:space:]]\{1,\}'"$LE_DIR"'/live/\([^/]*\)/fullchain\.pem;.*#\1#p' <<<"$block" | head -n1)"
[[ -n "$cert_name" ]] || fail "the '@https $stack' block must use ssl_certificate $LE_DIR/live/<name>/fullchain.pem;"

if ! curl -fsS --max-time 5 "http://127.0.0.1:$api_port/health" >/dev/null 2>&1; then
  log "WARNING: the $stack API is not answering on 127.0.0.1:$api_port. Start it with: make $stack"
  log "Continuing: the certificate does not depend on it."
fi

log "Stack: $stack — certificate '$cert_name' for: ${domains[*]}"
log "Certificates folder: $LE_DIR (separate from /etc/letsencrypt)"
if [[ -e "/etc/letsencrypt/live/$cert_name" ]]; then
  log "NOTE: /etc/letsencrypt/live/$cert_name exists from an earlier setup. It is no longer used and is left"
  log "      untouched; remove it with the host's certbot if you like: sudo certbot delete --cert-name $cert_name"
fi
install -d -m 0755 "$LE_DIR"
install -d -m 0700 "$HOMEPICK_LE_WORK_DIR"

# ---------------------------------------------------------------- make sure port 80 serves challenges
./scripts/nginx-update.sh

if $preflight; then
  token="homepick-preflight-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')"
  printf ok > "$WEBROOT/.well-known/acme-challenge/$token"
  chmod 0644 "$WEBROOT/.well-known/acme-challenge/$token"
  unreachable=()
  for d in "${domains[@]}"; do
    # Nginx reloads asynchronously, so give the new workers a few seconds.
    body=""
    for _ in 1 2 3 4 5 6; do
      body="$(curl -fsS --max-time 10 "http://$d/.well-known/acme-challenge/$token" 2>/dev/null || true)"
      [[ "$body" == "ok" ]] && break
      sleep 1
    done
    if [[ "$body" == "ok" ]]; then log "Preflight OK: http://$d"; else unreachable+=("$d"); fi
  done
  rm -f "$WEBROOT/.well-known/acme-challenge/$token"
  if [[ ${#unreachable[@]} -gt 0 ]]; then
    fail "cannot reach the challenge path for: ${unreachable[*]}.
  Check that DNS A/AAAA records point to this server and port 80 is open in the firewall.
  (Re-run with --skip-preflight to try anyway.)"
  fi
fi

# ---------------------------------------------------------------- certificate
certbot_args=(certonly --webroot -w /var/www/certbot --cert-name "$cert_name"
  --non-interactive --agree-tos --keep-until-expiring --expand)
for d in "${domains[@]}"; do certbot_args+=(-d "$d"); done
if [[ -n "$email" ]]; then certbot_args+=(--email "$email"); else certbot_args+=(--register-unsafely-without-email); fi
$test_ca && certbot_args+=(--staging)
$force && certbot_args+=(--force-renewal)

$test_ca && log "Using the Let's Encrypt TEST CA: browsers will not trust this certificate."
log "Pulling the certbot image..."
"${compose[@]}" pull -q certbot || log "WARNING: could not pull the certbot image; using the local one."
"${compose[@]}" run --rm -T --no-deps certbot "${certbot_args[@]}"
[[ -f "$LE_DIR/live/$cert_name/fullchain.pem" ]] || fail "certbot finished but $LE_DIR/live/$cert_name/fullchain.pem is missing on the host."
log "Certificate is on the host at $LE_DIR/live/$cert_name"

# ---------------------------------------------------------------- enable HTTPS
./scripts/nginx-update.sh

if ! $test_ca; then
  sleep 1
  if curl -fsS --max-time 15 "https://${domains[0]}/health" >/dev/null 2>&1; then
    log "https://${domains[0]}/health responds over HTTPS."
  else
    log "WARNING: https://${domains[0]}/health did not respond. Check port 443, the containers and 'journalctl -u nginx'."
  fi
fi
log "Done. Renew with scripts/certbot-renew.sh from root's cron (e.g. twice daily)."
