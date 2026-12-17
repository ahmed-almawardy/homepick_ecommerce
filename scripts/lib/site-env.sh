# shellcheck shell=bash
# Shared by nginx-update.sh and certbot-issue.sh: read the Nginx site settings
# from the env files. Source it from the project root.
#
#   .env          (production)  NGINX_SERVER_NAME  default: portal.homepickeg.com
#                               API_HOST_PORT      default: 8300
#                               FRONTEND_HOST_PORT default: 3300
#   .env.staging  (staging)     NGINX_SERVER_NAME  default: staging.portal.homepickeg.com
#                               API_HOST_PORT      default: 8400
#                               FRONTEND_HOST_PORT default: 3400
#
# Staging is enabled only when .env.staging exists. NGINX_SERVER_NAME may list
# several hostnames separated by spaces (e.g. "portal.homepickeg.com www.portal.homepickeg.com").

DEFAULT_PROD_SERVER_NAME=portal.homepickeg.com

# Homepick's own Let's Encrypt folders on the host (bind-mounted into the certbot container by
# docker-compose.*.yml). Kept apart from /etc/letsencrypt and /var/www/certbot, which the host's
# own certbot and other sites may use.
# shellcheck disable=SC2034  # used by the scripts that source this file
HOMEPICK_LE_DIR=/etc/letsencrypt-homepick
# shellcheck disable=SC2034
HOMEPICK_LE_WORK_DIR=/var/lib/letsencrypt-homepick
# shellcheck disable=SC2034
HOMEPICK_ACME_DIR=/var/www/homepick-acme
DEFAULT_STAGING_SERVER_NAME=staging.portal.homepickeg.com

env_get() {  # env_get FILE KEY DEFAULT — last KEY=value in FILE, quotes and CR stripped
  local v=""
  if [[ -f "$1" ]]; then
    v="$(sed -n "s/^[[:space:]]*$2=//p" "$1" | tail -n1 | tr -d '"'"'"'\r')"
    v="$(xargs <<<"$v")"   # trim and squeeze surrounding whitespace
  fi
  printf '%s' "${v:-$3}"
}

_site_fail() { printf '[site-env] ERROR: %s\n' "$*" >&2; exit 1; }

_check_names() {  # _check_names FILE NAMES
  local n
  for n in $2; do
    [[ "$n" =~ ^[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?(\.[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?)+$ ]] \
      || _site_fail "NGINX_SERVER_NAME in $1: '$n' is not a plain hostname."
  done
}

_check_port() {  # _check_port FILE KEY VALUE
  [[ "$3" =~ ^[0-9]+$ && "$3" -ge 1 && "$3" -le 65535 ]] || _site_fail "$2 in $1 must be a port number (got '$3')."
}

load_site_env() {
  PROD_SERVER_NAME="$(env_get .env NGINX_SERVER_NAME "$DEFAULT_PROD_SERVER_NAME")"
  PROD_API_PORT="$(env_get .env API_HOST_PORT 8300)"
  PROD_FRONTEND_PORT="$(env_get .env FRONTEND_HOST_PORT 3300)"
  _check_names .env "$PROD_SERVER_NAME"
  _check_port .env API_HOST_PORT "$PROD_API_PORT"
  _check_port .env FRONTEND_HOST_PORT "$PROD_FRONTEND_PORT"

  HAVE_STAGING=false
  STAGING_SERVER_NAME="$DEFAULT_STAGING_SERVER_NAME"
  STAGING_API_PORT=8400
  STAGING_FRONTEND_PORT=3400
  if [[ -f .env.staging ]]; then
    HAVE_STAGING=true
    STAGING_SERVER_NAME="$(env_get .env.staging NGINX_SERVER_NAME "$DEFAULT_STAGING_SERVER_NAME")"
    STAGING_API_PORT="$(env_get .env.staging API_HOST_PORT 8400)"
    STAGING_FRONTEND_PORT="$(env_get .env.staging FRONTEND_HOST_PORT 3400)"
    _check_names .env.staging "$STAGING_SERVER_NAME"
    _check_port .env.staging API_HOST_PORT "$STAGING_API_PORT"
    _check_port .env.staging FRONTEND_HOST_PORT "$STAGING_FRONTEND_PORT"
    local n
    for n in $STAGING_SERVER_NAME; do
      [[ " $PROD_SERVER_NAME " != *" $n "* ]] || _site_fail "'$n' is in NGINX_SERVER_NAME of both .env and .env.staging."
    done
    [[ "$STAGING_API_PORT" != "$PROD_API_PORT" && "$STAGING_FRONTEND_PORT" != "$PROD_FRONTEND_PORT" ]] \
      || _site_fail "staging and production use the same API_HOST_PORT or FRONTEND_HOST_PORT."
  fi

  ALL_SERVER_NAMES="$PROD_SERVER_NAME"
  if $HAVE_STAGING; then ALL_SERVER_NAMES="$PROD_SERVER_NAME $STAGING_SERVER_NAME"; fi
  export PROD_SERVER_NAME PROD_API_PORT PROD_FRONTEND_PORT HAVE_STAGING \
         STAGING_SERVER_NAME STAGING_API_PORT STAGING_FRONTEND_PORT ALL_SERVER_NAMES
}

render_site_template() {  # render_site_template FILE — substitute {{PLACEHOLDERS}}
  sed -e "/^[[:space:]]*#/!s|{{ALL_SERVER_NAMES}}|$ALL_SERVER_NAMES|g" \
      -e "/^[[:space:]]*#/!s|{{PROD_SERVER_NAME}}|$PROD_SERVER_NAME|g" \
      -e "/^[[:space:]]*#/!s|{{PROD_API_PORT}}|$PROD_API_PORT|g" \
      -e "/^[[:space:]]*#/!s|{{PROD_FRONTEND_PORT}}|$PROD_FRONTEND_PORT|g" \
      -e "/^[[:space:]]*#/!s|{{STAGING_SERVER_NAME}}|$STAGING_SERVER_NAME|g" \
      -e "/^[[:space:]]*#/!s|{{STAGING_API_PORT}}|$STAGING_API_PORT|g" \
      -e "/^[[:space:]]*#/!s|{{STAGING_FRONTEND_PORT}}|$STAGING_FRONTEND_PORT|g" \
      "$1"
}

# ------------------------------------------------------------------------------ host checks
# Compose projects that are Homepick's own (docker-compose.prod.yml / docker-compose.staging.yml).
HOMEPICK_PROJECTS="nova-home-prod homepick-staging"

port_listener() {  # port_listener PORT -> "free", "ours:<project>" or "other:<what holds it>"
  local port="$1" project name line process
  if command -v docker >/dev/null 2>&1; then
    project="$(docker ps --filter "publish=$port" --format '{{.Label "com.docker.compose.project"}}' 2>/dev/null | head -n1)"
    name="$(docker ps --filter "publish=$port" --format '{{.Names}}' 2>/dev/null | head -n1)"
    if [[ -n "$name" ]]; then
      if [[ -n "$project" && " $HOMEPICK_PROJECTS " == *" $project "* ]]; then echo "ours:$project"
      else echo "other:Docker container '$name'${project:+ (project $project)}"; fi
      return
    fi
  fi
  line="$(ss -ltnpH "( sport = :$port )" 2>/dev/null | head -n1 || true)"
  if [[ -z "$line" ]]; then
    echo "free"
  else
    process="$(sed -n 's/.*users:(("\([^"]*\)".*/\1/p' <<<"$line")"
    echo "other:${process:-a process} listening on port $port"
  fi
}

server_name_conflicts() {  # server_name_conflicts "<our files>" NAME... -> "<name> <file>" per clash
  local ours="$1"; shift
  nginx -T 2>/dev/null | awk -v ours=" $ours " -v names="$*" '
    BEGIN { n = split(names, list, " "); for (i = 1; i <= n; i++) want[list[i]] = 1 }
    /^# configuration file / { file = $4; sub(/:$/, "", file); next }
    index(ours, " " file " ") || file ~ /\/snippets\/ecommerce-[a-z]+\.conf$/ { next }
    {
      line = $0; sub(/#.*/, "", line)
      if (line ~ /^[[:space:]]*server_name[[:space:]]/) {
        gsub(/;/, " ", line); m = split(line, parts, /[[:space:]]+/)
        for (i = 1; i <= m; i++) if (parts[i] in want) print parts[i], file
      }
    }' | sort -u
}

nginx_has_http2_directive() {  # Nginx 1.25.1+ uses "http2 on;" instead of "listen ... http2"
  local version
  version="$(nginx -v 2>&1 | sed -n 's#.*nginx/\([0-9.]*\).*#\1#p')"
  [[ -n "$version" ]] && [[ "$(printf '%s\n%s\n' 1.25.1 "$version" | sort -V | head -n1)" == "1.25.1" ]]
}

adapt_http2() {  # filter: rewrite "listen 443 ssl http2;" for newer Nginx
  if command -v nginx >/dev/null 2>&1 && nginx_has_http2_directive; then
    sed -e 's/^\([[:space:]]*\)listen 443 ssl http2;/\1listen 443 ssl;\n\1http2 on;/' \
        -e 's/listen \[::\]:443 ssl http2;/listen [::]:443 ssl;/'
  else
    cat
  fi
}
