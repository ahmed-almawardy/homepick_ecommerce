#!/usr/bin/env bash
# Read-only check of this server before (and after) installing Homepick's Nginx site and
# certificates. It changes nothing. Run from the project folder:
#
#   sudo ./scripts/host-check.sh            # or: make host-check
#
# It reports other sites already on this Nginx, whether Homepick's hostnames and ports are
# free, the host's own certbot setup (which Homepick leaves alone), Homepick's certificates,
# Docker, DNS and the renewal cron job. Exit code 1 means something must be fixed first.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2

# shellcheck source=scripts/lib/site-env.sh
source scripts/lib/site-env.sh

problems=0
warnings=0
ok()      { printf '  \033[32m✓\033[0m %s\n' "$*"; }
info()    { printf '    %s\n' "$*"; }
warn()    { printf '  \033[33m!\033[0m %s\n' "$*"; warnings=$((warnings + 1)); }
problem() { printf '  \033[31m✗\033[0m %s\n' "$*"; problems=$((problems + 1)); }
section() { printf '\n\033[1m%s\033[0m\n' "$*"; }

[[ $EUID -eq 0 ]] || { echo "Run as root (sudo) so Nginx and certificate details can be read."; exit 2; }

load_site_env

cert_expiry() { openssl x509 -enddate -noout -in "$1" 2>/dev/null | cut -d= -f2; }

# ------------------------------------------------------------------------------------------
section "1. Homepick settings (from .env / .env.staging)"
info "Production: $PROD_SERVER_NAME -> API 127.0.0.1:$PROD_API_PORT, storefront 127.0.0.1:$PROD_FRONTEND_PORT"
if $HAVE_STAGING; then
  info "Staging:    $STAGING_SERVER_NAME -> API 127.0.0.1:$STAGING_API_PORT, storefront 127.0.0.1:$STAGING_FRONTEND_PORT"
else
  info "Staging:    not configured (.env.staging does not exist)"
fi
[[ -f .env ]] || warn ".env not found: production defaults are shown. Create it from .env.production.example."

# ------------------------------------------------------------------------------------------
section "2. Nginx"
if ! command -v nginx >/dev/null 2>&1; then
  problem "Nginx is not installed (sudo apt-get install nginx)."
else
  ok "$(nginx -v 2>&1 | sed 's/^nginx version: //')"
  if nginx -t >/dev/null 2>&1; then ok "current configuration passes nginx -t"
  else problem "the current Nginx configuration already fails nginx -t; fix that first (run: sudo nginx -t)."; fi
  if nginx_has_http2_directive; then info "Homepick's site will use \"http2 on;\" (Nginx 1.25.1+)."; fi
  if systemctl is-active --quiet nginx 2>/dev/null || { [[ -s /run/nginx.pid ]] && kill -0 "$(cat /run/nginx.pid)" 2>/dev/null; }; then
    ok "Nginx is running"
  else
    warn "Nginx is not running (sudo systemctl start nginx)"
  fi

  if [[ -d /etc/nginx/sites-available ]]; then site=/etc/nginx/sites-available/ecommerce; link=/etc/nginx/sites-enabled/ecommerce
  else site=/etc/nginx/conf.d/ecommerce.conf; link=""; fi
  echo
  info "Other sites on this Nginx (left untouched by Homepick's scripts):"
  nginx -T 2>/dev/null | awk -v ours=" $site ${link} " '
    /^# configuration file / { file = $4; sub(/:$/, "", file); next }
    index(ours, " " file " ") || file ~ /\/snippets\/ecommerce-[a-z]+\.conf$/ { next }
    { line = $0; sub(/#.*/, "", line) }
    line ~ /^[[:space:]]*server_name[[:space:]]/ {
      gsub(/^[[:space:]]*server_name[[:space:]]+|;.*$/, "", line)
      n = split(line, parts, /[[:space:]]+/)
      for (i = 1; i <= n; i++) if (parts[i] != "" && !((file, parts[i]) in had)) { had[file, parts[i]] = 1; seen[file] = seen[file] " " parts[i] }
    }
    END { for (f in seen) printf "      %s:%s\n", f, seen[f] }' | sort
  read -r -a our_names <<<"$ALL_SERVER_NAMES"
  conflicts="$(server_name_conflicts "$site ${link}" "${our_names[@]}")"
  if [[ -n "$conflicts" ]]; then
    while read -r name file; do problem "$name is already a server_name in $file"; done <<<"$conflicts"
  else
    ok "no other site uses ${our_names[*]}"
  fi
  if [[ -f "$site" ]]; then
    ok "Homepick site installed: $site${link:+ (enabled: $([[ -L $link ]] && echo yes || echo NO))}"
  else
    info "Homepick site not installed yet ($site) — certbot-issue.sh installs it."
  fi
fi

# ------------------------------------------------------------------------------------------
section "3. Ports Homepick publishes on 127.0.0.1"
check_port() {
  local port="$1" label="$2" owner
  owner="$(port_listener "$port")"
  case "$owner" in
    free)   ok "$port ($label) is free" ;;
    ours:*) ok "$port ($label) is Homepick (${owner#ours:})" ;;
    *)      problem "$port ($label) is used by ${owner#other:}. Choose another port in the env file." ;;
  esac
}
check_port "$PROD_API_PORT" "production API"
check_port "$PROD_FRONTEND_PORT" "production storefront"
if $HAVE_STAGING; then
  check_port "$STAGING_API_PORT" "staging API"
  check_port "$STAGING_FRONTEND_PORT" "staging storefront"
fi

# ------------------------------------------------------------------------------------------
section "4. The host's own Let's Encrypt (/etc/letsencrypt) — Homepick does not touch it"
if command -v certbot >/dev/null 2>&1; then
  info "Host certbot: $(command -v certbot) ($(certbot --version 2>&1 | tail -n1))"
else
  info "No certbot command on the host."
fi
timers="$(systemctl list-timers --all 2>/dev/null | grep -Eo '[^ ]*certbot[^ ]*\.timer' | sort -u | tr '\n' ' ')"
[[ -n "$timers" ]] && info "Host renewal timer(s): $timers(they renew /etc/letsencrypt only)"
if [[ -d /etc/letsencrypt/live ]]; then
  for dir in /etc/letsencrypt/live/*/; do
    [[ -f "$dir/fullchain.pem" ]] || continue
    name="$(basename "$dir")"
    info "certificate '$name' expires $(cert_expiry "$dir/fullchain.pem")"
    if [[ "$name" == homepick || "$name" == homepick-staging ]]; then
      warn "'$name' in /etc/letsencrypt is from an older Homepick setup and is no longer used. Optional clean-up: sudo certbot delete --cert-name $name"
    fi
  done
  hooks="$(find /etc/letsencrypt/renewal-hooks -type f 2>/dev/null | tr '\n' ' ')"
  [[ -n "$hooks" ]] && info "Renewal hooks (host certbot only): $hooks"
else
  info "/etc/letsencrypt has no certificates."
fi

# ------------------------------------------------------------------------------------------
section "5. Homepick's certificates ($HOMEPICK_LE_DIR)"
found=false
for cert in homepick homepick-staging; do
  file="$HOMEPICK_LE_DIR/live/$cert/fullchain.pem"
  if [[ -f "$file" ]]; then
    found=true
    expiry="$(cert_expiry "$file")"
    if openssl x509 -checkend $((14 * 86400)) -noout -in "$file" >/dev/null 2>&1; then ok "'$cert' valid until $expiry"
    else warn "'$cert' expires soon ($expiry): run sudo ./scripts/certbot-renew.sh"; fi
  fi
done
$found || info "None yet — certbot-issue.sh creates them here."
info "Challenge files: $HOMEPICK_ACME_DIR (other sites keep using their own, e.g. /var/www/certbot)"

# ------------------------------------------------------------------------------------------
section "6. Docker"
if ! docker compose version >/dev/null 2>&1; then
  problem "Docker Compose v2 is not available."
else
  ok "$(docker compose version | head -n1)"
  for port in 80 443; do
    holder="$(docker ps --filter "publish=$port" --format '{{.Names}}' | head -n1)"
    [[ -n "$holder" ]] && problem "container '$holder' publishes port $port; the host's Nginx needs ports 80/443."
  done
  running="$(docker ps --format '{{.Label "com.docker.compose.project"}} {{.Names}} {{.Status}}' | grep -E "^($(tr ' ' '|' <<<"$HOMEPICK_PROJECTS")) " || true)"
  if [[ -n "$running" ]]; then while read -r _ name status; do info "running: $name ($status)"; done <<<"$running"
  else info "No Homepick containers running yet (make prod)."; fi
fi

# ------------------------------------------------------------------------------------------
section "7. DNS"
# AWS: ask the instance metadata service (IMDSv2 needs a token), otherwise a public lookup.
imds_token="$(curl -fsS --max-time 2 -X PUT http://169.254.169.254/latest/api/token -H 'X-aws-ec2-metadata-token-ttl-seconds: 60' 2>/dev/null || true)"
public_ip="$(curl -fsS --max-time 2 ${imds_token:+-H "X-aws-ec2-metadata-token: $imds_token"} http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || true)"
[[ -n "$public_ip" ]] || public_ip="$(curl -fsS --max-time 5 https://checkip.amazonaws.com 2>/dev/null | tr -d '[:space:]' || true)"
[[ -n "$public_ip" ]] && info "This server's public IP: $public_ip"
for name in "${our_names[@]}"; do
  ips="$(getent ahostsv4 "$name" 2>/dev/null | awk '{print $1}' | sort -u | tr '\n' ' ')"
  if [[ -z "$ips" ]]; then problem "$name does not resolve. Add a DNS A record pointing to ${public_ip:-this server}."
  elif [[ -n "$public_ip" && " $ips" != *" $public_ip "* ]]; then warn "$name points to ${ips}but this server is $public_ip (fine only behind a proxy/CDN)."
  else ok "$name -> $ips"; fi
done

# ------------------------------------------------------------------------------------------
section "8. Renewal"
if grep -q "scripts/certbot-renew.sh" <<<"$(crontab -l 2>/dev/null)"; then ok "root's crontab runs scripts/certbot-renew.sh"
elif $found; then warn "no cron job for scripts/certbot-renew.sh yet (see docs/DEPLOYMENT.md, Renew certificates)"
else info "Add the renewal cron job after issuing the first certificate."; fi

echo
if ((problems)); then printf '\033[31m%d problem(s)\033[0m and %d warning(s). Fix the problems before continuing.\n' "$problems" "$warnings"; exit 1; fi
printf '\033[32mNo problems\033[0m (%d warning(s)).\n' "$warnings"
