#!/usr/bin/env bash
# Install the project's Nginx configuration on this host and reload Nginx.
#
#   nginx-config/ecommerce            -> /etc/nginx/sites-available/ecommerce (+ sites-enabled link)
#   nginx-config/snippets/*.conf      -> /etc/nginx/snippets/
#
#   sudo scripts/nginx-update.sh            # install, test, reload
#   scripts/nginx-update.sh --print         # show what would be installed (no root needed)
#
# {{PLACEHOLDERS}} in nginx-config/ecommerce are filled in from the env files
# (see scripts/lib/site-env.sh): server_name comes from NGINX_SERVER_NAME in .env
# (default portal.homepickeg.com) and .env.staging; upstream ports from
# API_HOST_PORT / FRONTEND_HOST_PORT. Staging is served only if .env.staging exists.
#
# It never changes other sites: it only writes the ecommerce site file and the
# ecommerce-*.conf snippets, and it stops if a Homepick hostname is already used by another
# site or a Homepick port is held by something that isn't Homepick.
#
# HTTPS blocks ("# @https <stack>" ... "# @end") whose certificate doesn't exist yet
# are left out, so Nginx can start before scripts/certbot-issue.sh has run. Every
# install is tested with `nginx -t`; if the test fails, the previous files are put back.
set -euo pipefail
cd "$(dirname "$0")/.."

SITE=ecommerce
SRC_SITE=nginx-config/$SITE
SRC_SNIPPETS=nginx-config/snippets
NGINX_DIR=/etc/nginx
BACKUP_ROOT=/var/backups/ecommerce-nginx

log()  { printf '[nginx-update] %s\n' "$*"; }
fail() { printf '[nginx-update] ERROR: %s\n' "$*" >&2; exit 1; }

usage() {
  cat <<'EOF'
Usage: sudo scripts/nginx-update.sh [--print] [-h]

  --print     Print the site file as it would be installed, then exit (no changes)
  --render    Print the site with every HTTPS block kept (used by certbot-issue.sh)
  -h, --help  Show this help
EOF
}

print_only=false
render_all=false
while [[ $# -gt 0 ]]; do
  case "$1" in
    --print)   print_only=true; shift ;;
    --render)  render_all=true; shift ;;
    -h|--help) usage; exit 0 ;;
    *) usage >&2; fail "unknown option: $1" ;;
  esac
done

[[ -f "$SRC_SITE" ]] || fail "$SRC_SITE not found"
# shellcheck source=scripts/lib/site-env.sh
source scripts/lib/site-env.sh
load_site_env

# Fill in the env values, then drop: the staging block when .env.staging is absent,
# HTTPS blocks whose certificate is missing (unless KEEP_ALL), and IPv6 listeners if asked.
render() {  # render STRIP_IPV6(true|false) [KEEP_ALL(true|false)]
  render_site_template "$SRC_SITE" | adapt_http2 | awk -v strip_v6="$1" -v keep_all="${2:-false}" -v have_staging="$HAVE_STAGING" '
    /^[[:space:]]*#[[:space:]]*@https[[:space:]]/ { inb = 1; label = $3; cert = ""; buf = $0 ORS; next }
    inb && /^[[:space:]]*#[[:space:]]*@end/ {
      buf = buf $0 ORS
      if (label == "staging" && have_staging != "true")
        printf "# [nginx-update] HTTPS block \"%s\" left out: .env.staging does not exist\n", label
      else if (keep_all == "true" || (cert != "" && system("test -f \"" cert "\"") == 0)) printf "%s", buf
      else printf "# [nginx-update] HTTPS block \"%s\" left out: %s does not exist yet\n", label, cert
      inb = 0; next
    }
    strip_v6 == "true" && /^[[:space:]]*listen[[:space:]]+\[::\]/ { next }
    inb {
      buf = buf $0 ORS
      if ($1 == "ssl_certificate") { cert = $2; sub(/;$/, "", cert) }
      next
    }
    { print }
    END { if (inb) { print "# [nginx-update] ERROR: unterminated @https block" > "/dev/stderr"; exit 1 } }
  '
}

if $render_all; then
  render false true
  exit 0
fi
if $print_only; then
  render false
  exit 0
fi

[[ $EUID -eq 0 ]] || fail "run as root (sudo); use --print to preview without root."
command -v nginx >/dev/null 2>&1 || fail "Nginx is not installed on this host (e.g. apt-get install nginx)."

log "Production: $PROD_SERVER_NAME -> 127.0.0.1:$PROD_API_PORT (API), 127.0.0.1:$PROD_FRONTEND_PORT (storefront)"
if $HAVE_STAGING; then
  log "Staging:    $STAGING_SERVER_NAME -> 127.0.0.1:$STAGING_API_PORT (API), 127.0.0.1:$STAGING_FRONTEND_PORT (storefront)"
else
  log "Staging:    not configured (.env.staging does not exist)"
fi

# Debian/Ubuntu layout, or conf.d on distributions without sites-available.
if [[ -d $NGINX_DIR/sites-available && -d $NGINX_DIR/sites-enabled ]]; then
  dest_site=$NGINX_DIR/sites-available/$SITE
  dest_link=$NGINX_DIR/sites-enabled/$SITE
else
  dest_site=$NGINX_DIR/conf.d/$SITE.conf
  dest_link=""
fi
dest_snippets=$NGINX_DIR/snippets

# ------------------------------------------------------------------ don't collide with other sites
read -r -a our_names <<<"$ALL_SERVER_NAMES"
conflicts="$(server_name_conflicts "$dest_site ${dest_link:-}" "${our_names[@]}" || true)"
if [[ -n "$conflicts" ]]; then
  fail "these hostnames are already used by another Nginx site, so Homepick would not get their traffic:
  ${conflicts//$'\n'/$'\n'  }
Use a different NGINX_SERVER_NAME in .env / .env.staging, or remove them from that site first."
fi
ports_to_check=("$PROD_API_PORT:production API" "$PROD_FRONTEND_PORT:production storefront")
if $HAVE_STAGING; then ports_to_check+=("$STAGING_API_PORT:staging API" "$STAGING_FRONTEND_PORT:staging storefront"); fi
for entry in "${ports_to_check[@]}"; do
  port="${entry%%:*}"; owner="$(port_listener "$port")"
  if [[ "$owner" == other:* ]]; then
    fail "port $port (${entry#*:}) is used by ${owner#other:}, not Homepick. Nginx would send Homepick visitors there.
Pick a free port for API_HOST_PORT / FRONTEND_HOST_PORT in the env file, then run make prod / make staging."
  fi
done


# Back up everything we are about to replace.
backup="$BACKUP_ROOT/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$backup/snippets"
[[ -f "$dest_site" ]] && cp -p "$dest_site" "$backup/$SITE"
for f in "$SRC_SNIPPETS"/*.conf; do
  [[ -f "$dest_snippets/$(basename "$f")" ]] && cp -p "$dest_snippets/$(basename "$f")" "$backup/snippets/"
done

restore() {
  log "Restoring the previous configuration from $backup"
  if [[ -f "$backup/$SITE" ]]; then cp -p "$backup/$SITE" "$dest_site"; else rm -f "$dest_site" ${dest_link:+"$dest_link"}; fi
  for f in "$SRC_SNIPPETS"/*.conf; do
    b="$backup/snippets/$(basename "$f")"
    if [[ -f "$b" ]]; then cp -p "$b" "$dest_snippets/"; else rm -f "$dest_snippets/$(basename "$f")"; fi
  done
}

install_files() {  # install_files STRIP_IPV6
  local tmp
  tmp="$(mktemp)"
  render "$1" > "$tmp"
  mkdir -p "$dest_snippets" "$HOMEPICK_ACME_DIR/.well-known/acme-challenge"
  chmod 0755 "$HOMEPICK_ACME_DIR" "$HOMEPICK_ACME_DIR/.well-known" "$HOMEPICK_ACME_DIR/.well-known/acme-challenge"
  install -m 0644 "$SRC_SNIPPETS"/*.conf "$dest_snippets/"
  install -m 0644 "$tmp" "$dest_site"
  rm -f "$tmp"
  if [[ -n "$dest_link" ]]; then ln -sfn "$dest_site" "$dest_link"; fi
}

install_files false
grep -h '^# \[nginx-update\]' "$dest_site" | sed 's/^# \[nginx-update\] /[nginx-update] /' || true

if ! test_out="$(nginx -t 2>&1)"; then
  printf '%s\n' "$test_out"
  if ! grep -q '\[::\]' <<<"$test_out"; then
    restore; fail "Nginx rejected the configuration (see above). The previous files were restored."
  fi
  log "IPv6 is not available here; installing without the [::] listeners."
  install_files true
  if ! nginx -t 2>&1; then restore; fail "Nginx rejected the configuration (see above). The previous files were restored."; fi
fi

if command -v systemctl >/dev/null 2>&1 && [[ -d /run/systemd/system ]]; then
  if systemctl is-active --quiet nginx; then systemctl reload nginx; else systemctl enable --now nginx; fi
elif [[ -s /run/nginx.pid ]] && kill -0 "$(cat /run/nginx.pid)" 2>/dev/null; then
  nginx -s reload
else
  nginx
fi

log "Installed $dest_site${dest_link:+ (enabled via $dest_link)} and $dest_snippets/ecommerce-*.conf; Nginx reloaded."
log "Backup of the previous files: $backup"
