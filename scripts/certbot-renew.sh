#!/usr/bin/env bash
# Renew Homepick's Let's Encrypt certificates with the dockerized certbot and reload the
# host's Nginx when one changed. The container only sees Homepick's own folder on the host,
# /etc/letsencrypt-homepick, so it renews Homepick's certificates (prod and staging) and never
# touches /etc/letsencrypt or certificates the host's own certbot manages for other sites.
#
#   sudo scripts/certbot-renew.sh            # renew if within 30 days of expiry
#   sudo scripts/certbot-renew.sh --dry-run  # test renewal against the Let's Encrypt test CA, changes nothing
#   sudo scripts/certbot-renew.sh --force    # renew now regardless of expiry
#
# Safe to run often: certbot does nothing until the certificate is close to expiry.
# Example root crontab entry (twice a day):
#   17 3,15 * * * /opt/homepick/scripts/certbot-renew.sh >> /var/log/homepick-certbot-renew.log 2>&1
set -euo pipefail
cd "$(dirname "$0")/.."


usage() {
  cat <<'EOF'
Usage: sudo scripts/certbot-renew.sh [--stack prod|staging] [--dry-run] [--force] [-h]

  --stack     Which Compose file and env file to run certbot with
              (default: prod if .env exists, otherwise staging). All certificates are renewed either way.
  --dry-run   Simulate renewal against the Let's Encrypt test CA; no certificate or Nginx change
  --force     Renew even if the certificate is not close to expiry
  -h, --help  Show this help
EOF
}

log()  { printf '[%s certbot-renew] %s\n' "$(date -u +%FT%TZ)" "$*"; }
fail() { log "ERROR: $*" >&2; exit 1; }

stack=""
dry_run=false
renew_args=(renew --non-interactive)
while [[ $# -gt 0 ]]; do
  case "$1" in
    --stack)   [[ $# -ge 2 ]] || fail "$1 needs a value"; stack="$2"; shift 2 ;;
    --dry-run) dry_run=true; renew_args+=(--dry-run); shift ;;
    --force)   renew_args+=(--force-renewal); shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; fail "unknown option: $1" ;;
  esac
done

# Cron has a minimal PATH; make sure docker and nginx are found.
export PATH="$PATH:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
[[ $EUID -eq 0 ]] || fail "run as root (sudo): it reloads the host's Nginx."
docker compose version >/dev/null 2>&1 || fail "Docker Compose v2 is required"
if [[ -z "$stack" ]]; then
  if [[ -f .env ]]; then stack=prod; elif [[ -f .env.staging ]]; then stack=staging; else fail "no .env or .env.staging in $(pwd)"; fi
fi
case "$stack" in
  prod)    ENV_FILE=.env ;;
  staging) ENV_FILE=.env.staging ;;
  *) fail "--stack must be prod or staging" ;;
esac
[[ -f "$ENV_FILE" ]] || fail "$ENV_FILE not found in $(pwd)"
compose=(docker compose --env-file "$ENV_FILE" -f "docker-compose.$stack.yml")

# shellcheck source=scripts/lib/site-env.sh
source scripts/lib/site-env.sh
LETSENCRYPT_DIR="$HOMEPICK_LE_DIR"

# Prevent overlapping runs (e.g. a manual run during the cron run).
if command -v flock >/dev/null 2>&1; then
  exec 9>/run/homepick-certbot-renew.lock
  flock -n 9 || fail "another renewal is already running"
fi

# Fingerprint of every live certificate; changes when any of them is renewed.
fingerprint() {
  local f
  for f in "$LETSENCRYPT_DIR"/live/*/fullchain.pem; do
    [[ -e "$f" ]] && printf '%s %s\n' "$f" "$(sha256sum "$(readlink -f "$f")" | cut -d' ' -f1)"
  done
  return 0
}
before="$(fingerprint)"
[[ -n "$before" ]] || fail "no certificates in $LETSENCRYPT_DIR/live. Run scripts/certbot-issue.sh first."

log "Running certbot ${renew_args[*]} in Docker ($stack stack)..."
"${compose[@]}" pull -q certbot || log "WARNING: could not pull the certbot image; using the local one."
"${compose[@]}" run --rm -T --no-deps certbot "${renew_args[@]}"

if $dry_run; then
  log "Dry run finished; nothing changed."
  exit 0
fi

after="$(fingerprint)"
if [[ "$before" == "$after" ]]; then
  log "No certificate was due for renewal; Nginx left as is."
  exit 0
fi

log "Certificate(s) renewed; reloading the host's Nginx..."
nginx -t
if command -v systemctl >/dev/null 2>&1 && [[ -d /run/systemd/system ]]; then
  if systemctl is-active --quiet nginx; then
    systemctl reload nginx
  else
    log "Nginx is not running; it will load the new certificate when it starts."
    exit 0
  fi
elif [[ -s /run/nginx.pid ]] && kill -0 "$(cat /run/nginx.pid)" 2>/dev/null; then
  nginx -s reload
else
  log "Nginx is not running; it will load the new certificate when it starts."
  exit 0
fi
log "Nginx reloaded with the new certificate."
